#!/usr/bin/env python3
"""
기본 실행:
---------
python hardware_benchmark.py --model openai/gpt-oss-120b

커스텀 설정:
-----------
python hardware_benchmark.py \
  --base-url http://localhost:8000 \
  --model openai/gpt-oss-120b \
  --input-tokens 1000 \
  --output-tokens 1000 \
  --phase-duration 180 \
  --concurrency 1,2,4,8,16,32,64,128,192,256 \
  --api-key your-api-key-here \
  --output results.json
"""

import asyncio
import time
import statistics
import argparse
import json
import random
from dataclasses import dataclass, asdict
from typing import List, Optional
from datetime import datetime
import aiohttp  # pip install "aiohttp>=3.9.0"
from transformers import AutoTokenizer  # pip install "transformers>=4.30.0"


@dataclass
class QueryResult:
    """개별 쿼리 결과"""
    success: bool
    ttft: Optional[float]  # Time to First Token (초)
    end_to_end_latency: Optional[float]  # 전체 응답 시간 (초)
    output_speed: Optional[float]  # 출력 속도 (tokens/s)
    prompt_tokens: int
    completion_tokens: int
    completion_time: float  # 쿼리 완료 시각 (phase 시작 기준)
    error: Optional[str] = None


@dataclass
class PhaseResult:
    """각 동시성 레벨의 결과"""
    concurrency: int
    duration: float  # 실제 측정 시간 (초)
    total_queries: int
    successful_queries: int
    failed_queries: int
    response_rate: float  # %

    # System-level metrics
    system_output_throughput: float  # tokens/s

    # Per-query metrics (medians)
    median_ttft: Optional[float]
    median_end_to_end_latency: Optional[float]
    median_output_speed: Optional[float]

    total_input_tokens: int
    total_output_tokens: int


class HardwareBenchmark:
    def __init__(
        self,
        base_url: str,
        model_name: str,
        input_tokens: int = 1000,
        output_tokens: int = 1000,
        phase_duration: int = 180,  # 3분
        api_key: str = "EMPTY"
    ):
        self.base_url = base_url.rstrip('/')
        self.model_name = model_name
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.phase_duration = phase_duration
        self.api_key = api_key

        # 모델의 토크나이저 로드
        print(f"토크나이저 로딩 중: {model_name}...")
        self.tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)

        # 정확히 input_tokens 개수의 토큰으로 프롬프트 생성
        self.test_prompt = self._generate_prompt(input_tokens)
        print(f"프롬프트 생성 완료 (목표 토큰: {input_tokens}개)")

    def _generate_prompt(self, target_tokens: int) -> str:
        """정확히 target_tokens 개수의 랜덤 토큰으로 프롬프트 생성 (vLLM bench serve 방식)"""
        vocab_size = self.tokenizer.vocab_size
        # 정확히 target_tokens 개수의 랜덤 토큰 ID 생성
        random_token_ids = [random.randint(0, vocab_size - 1) for _ in range(target_tokens)]
        # 토큰 ID를 텍스트로 디코드
        prompt = self.tokenizer.decode(random_token_ids, skip_special_tokens=True)

        # 실제 토큰 수 검증
        actual_tokens = len(self.tokenizer.encode(prompt, add_special_tokens=True))
        print(f"생성된 프롬프트 토큰 수: {actual_tokens} (목표: {target_tokens})")
        if abs(actual_tokens - target_tokens) > target_tokens * 0.1:  # 10% 이상 차이나면 경고
            print(f"경고: 토큰 수가 목표치와 {abs(actual_tokens - target_tokens)}개 차이납니다.")

        return prompt

    async def send_single_query(self, session: aiohttp.ClientSession, phase_start_time: float) -> QueryResult:
        """단일 쿼리 실행 및 메트릭 측정"""
        url = f"{self.base_url}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "user", "content": self.test_prompt}
            ],
            "max_tokens": self.output_tokens,
            "stream": True,  # Streaming 활성화
            "stream_options": {"include_usage": True},  # usage 정보 포함
            "temperature": 0.7
        }

        start_time = time.time()
        first_token_time = None
        completion_tokens = 0
        prompt_tokens = 0
        has_content = False  # 컨텐츠 생성 여부 확인용

        try:
            async with session.post(url, json=payload, headers=headers) as response:
                if response.status != 200:
                    error_text = await response.text()
                    error_time = time.time()
                    return QueryResult(
                        success=False,
                        ttft=None,
                        end_to_end_latency=None,
                        output_speed=None,
                        prompt_tokens=0,
                        completion_tokens=0,
                        completion_time=error_time - phase_start_time,
                        error=f"HTTP {response.status}: {error_text}"
                    )

                # Streaming 응답 처리 (SSE 형식)
                buffer = b""
                async for chunk in response.content.iter_any():
                    buffer += chunk

                    # 라인 단위로 처리
                    while b"\n" in buffer:
                        line_bytes, buffer = buffer.split(b"\n", 1)
                        line = line_bytes.decode('utf-8', errors='ignore').strip()

                        if not line or not line.startswith('data: '):
                            continue

                        data_str = line[6:]  # 'data: ' 제거
                        if data_str == '[DONE]':
                            break

                        try:
                            data = json.loads(data_str)

                            # 첫 토큰 시간 기록
                            if first_token_time is None and 'choices' in data and len(data['choices']) > 0:
                                delta = data['choices'][0].get('delta', {})
                                if 'content' in delta and delta['content']:
                                    first_token_time = time.time()
                                    has_content = True

                            # 컨텐츠 생성 확인
                            if 'choices' in data and len(data['choices']) > 0:
                                delta = data['choices'][0].get('delta', {})
                                if 'content' in delta and delta['content']:
                                    has_content = True

                            # usage 정보가 있으면 기록 (vLLM은 stream_options로 마지막 chunk에 포함)
                            if 'usage' in data:
                                prompt_tokens = data['usage'].get('prompt_tokens', 0)
                                completion_tokens = data['usage'].get('completion_tokens', 0)

                        except json.JSONDecodeError:
                            continue

            end_time = time.time()

            # 메트릭 계산
            if first_token_time is None or not has_content:
                # 응답은 받았지만 토큰이 생성되지 않음
                return QueryResult(
                    success=False,
                    ttft=None,
                    end_to_end_latency=end_time - start_time,
                    output_speed=None,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    completion_time=end_time - phase_start_time,
                    error="No content generated"
                )

            # usage 정보가 없으면 경고와 함께 실패 처리
            if completion_tokens == 0 or prompt_tokens == 0:
                return QueryResult(
                    success=False,
                    ttft=first_token_time - start_time,
                    end_to_end_latency=end_time - start_time,
                    output_speed=None,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    completion_time=end_time - phase_start_time,
                    error=f"Missing usage info (prompt_tokens={prompt_tokens}, completion_tokens={completion_tokens})"
                )

            ttft = first_token_time - start_time
            end_to_end_latency = end_time - start_time
            generation_time = end_time - first_token_time

            # Output speed: 첫 토큰 이후의 생성 속도
            output_speed = completion_tokens / generation_time if generation_time > 0 else 0

            return QueryResult(
                success=True,
                ttft=ttft,
                end_to_end_latency=end_to_end_latency,
                output_speed=output_speed,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                completion_time=end_time - phase_start_time
            )

        except Exception as e:
            end_time = time.time()
            return QueryResult(
                success=False,
                ttft=None,
                end_to_end_latency=end_time - start_time,
                output_speed=None,
                prompt_tokens=0,
                completion_tokens=0,
                completion_time=end_time - phase_start_time,
                error=str(e)
            )

    async def run_worker(
        self,
        session: aiohttp.ClientSession,
        results_queue: asyncio.Queue,
        stop_event: asyncio.Event,
        phase_start_time: float
    ):
        """워커: 지속적으로 쿼리를 보내고 결과를 큐에 저장"""
        while not stop_event.is_set():
            result = await self.send_single_query(session, phase_start_time)
            await results_queue.put(result)

    async def run_phase(self, concurrency: int) -> PhaseResult:
        """특정 동시성 레벨로 벤치마크 페이즈 실행"""
        print(f"\n{'='*60}")
        print(f"동시성 레벨 {concurrency} 테스트 시작 (목표: {self.phase_duration}초)")
        print(f"{'='*60}")

        results_queue = asyncio.Queue()
        stop_event = asyncio.Event()

        # Timeout 설정 (더 긴 타임아웃)
        timeout = aiohttp.ClientTimeout(total=600, connect=60, sock_read=300)

        phase_start = time.time()

        async with aiohttp.ClientSession(timeout=timeout) as session:
            # 워커 시작
            workers = [
                asyncio.create_task(self.run_worker(session, results_queue, stop_event, phase_start))
                for _ in range(concurrency)
            ]

            # 페이즈 실행
            await asyncio.sleep(self.phase_duration)

            # 워커 중지
            stop_event.set()
            await asyncio.gather(*workers, return_exceptions=True)

        # 결과 수집 - phase_duration 이내에 완료된 것만
        all_results: List[QueryResult] = []
        while not results_queue.empty():
            all_results.append(await results_queue.get())

        # phase_duration 이내에 완료된 쿼리만 필터링
        results = [r for r in all_results if r.completion_time <= self.phase_duration]

        # 통계 계산 - 정확히 phase_duration 사용
        actual_duration = self.phase_duration
        successful_results = [r for r in results if r.success]

        total_queries = len(results)
        successful_queries = len(successful_results)
        failed_queries = total_queries - successful_queries
        response_rate = (successful_queries / total_queries * 100) if total_queries > 0 else 0

        # 토큰 수 집계
        total_input_tokens = sum(r.prompt_tokens for r in results)
        total_output_tokens = sum(r.completion_tokens for r in successful_results)

        # System Output Throughput
        system_output_throughput = total_output_tokens / actual_duration if actual_duration > 0 else 0

        # Per-query 메트릭 (중앙값)
        if successful_results:
            ttfts = [r.ttft for r in successful_results if r.ttft is not None]
            latencies = [r.end_to_end_latency for r in successful_results if r.end_to_end_latency is not None]
            output_speeds = [r.output_speed for r in successful_results if r.output_speed is not None]

            median_ttft = statistics.median(ttfts) if ttfts else None
            median_latency = statistics.median(latencies) if latencies else None
            median_output_speed = statistics.median(output_speeds) if output_speeds else None
        else:
            median_ttft = median_latency = median_output_speed = None

        # 결과 출력
        print(f"\n동시성 {concurrency}: {successful_queries}개 완료, System Throughput: {system_output_throughput:.2f} tok/s", end="")
        if successful_results and median_output_speed:
            print(f", Median Speed: {median_output_speed:.2f} tok/s", end="")
        if failed_queries > 0:
            print(f" ({failed_queries}개 실패)", end="")
        print()

        # 실패한 쿼리 에러 요약
        if failed_queries > 0:
            error_summary = {}
            for r in results:
                if not r.success and r.error:
                    error_key = r.error[:80]  # 처음 80자만 사용
                    error_summary[error_key] = error_summary.get(error_key, 0) + 1
            print(f"  실패 원인 요약:")
            for error, count in sorted(error_summary.items(), key=lambda x: x[1], reverse=True):
                print(f"    - {error}: {count}건")

        return PhaseResult(
            concurrency=concurrency,
            duration=actual_duration,
            total_queries=total_queries,
            successful_queries=successful_queries,
            failed_queries=failed_queries,
            response_rate=response_rate,
            system_output_throughput=system_output_throughput,
            median_ttft=median_ttft,
            median_end_to_end_latency=median_latency,
            median_output_speed=median_output_speed,
            total_input_tokens=total_input_tokens,
            total_output_tokens=total_output_tokens
        )

    async def run_benchmark(
        self,
        concurrency_levels: Optional[List[int]] = None,
        output_file: Optional[str] = None,
        auto_stop: bool = True,
        plateau_threshold: float = 0.0
    ) -> List[PhaseResult]:
        """전체 벤치마크 실행

        Args:
            concurrency_levels: 테스트할 동시성 레벨 리스트
            output_file: 결과를 저장할 JSON 파일 경로
            auto_stop: 처리량 포화 시 자동 중단 여부 (기본값: True)
            plateau_threshold: 포화 감지 임계값 (%), 이 값보다 개선이 작으면 포화로 간주 (기본값: 0.0, 음수 진입 시 중단)
        """
        if concurrency_levels is None:
            concurrency_levels = [1, 2, 4, 8, 16, 32, 64, 128, 192, 256, 320, 384, 448, 512]
        
        print(f"\n{'='*60}")
        print(f"vLLM 하드웨어 벤치마크 시작")
        print(f"{'='*60}")
        print(f"서버: {self.base_url}")
        print(f"모델: {self.model_name}")
        print(f"입력 토큰: ~{self.input_tokens}")
        print(f"출력 토큰: {self.output_tokens}")
        print(f"페이즈 시간: {self.phase_duration}초")
        print(f"동시성 레벨: {concurrency_levels}")

        all_results = []

        for concurrency in concurrency_levels:
            phase_result = await self.run_phase(concurrency)
            all_results.append(phase_result)

            # 처리량 포화 상태 확인
            if len(all_results) >= 2:
                prev_throughput = all_results[-2].system_output_throughput
                curr_throughput = all_results[-1].system_output_throughput

                # 처리량 변화율 계산
                if prev_throughput > 0:
                    improvement = (curr_throughput - prev_throughput) / prev_throughput * 100
                    print(f"\n처리량 개선: {improvement:+.2f}%")

                    # 포화 감지: 개선이 임계값 미만이고 동시성이 충분히 높을 때
                    if auto_stop and improvement < plateau_threshold and concurrency >= 64:
                        print(f"\n{'='*60}")
                        print(f"처리량 포화 감지 ({improvement:.2f}% < {plateau_threshold}%)")
                        print(f"Peak 동시성 {concurrency}에서 벤치마크 자동 종료")
                        print(f"{'='*60}")
                        break
                    elif not auto_stop and improvement < 0:
                        # auto_stop이 비활성화되어도 성능 저하는 경고
                        print(f"  ⚠️  경고: 처리량이 감소했습니다. 시스템 과부하 가능성")

        # 최종 결과 요약
        print(f"\n{'='*60}")
        print(f"벤치마크 완료")
        print(f"{'='*60}")
        print(f"\n동시성별 처리량 요약:")
        print(f"{'동시성':>8} | {'처리량 (tok/s)':>15} | {'응답률 (%)':>12} | {'중앙값 TTFT (s)':>17} | {'중앙값 지연 (s)':>16}")
        print(f"{'-'*8}-+-{'-'*15}-+-{'-'*12}-+-{'-'*17}-+-{'-'*16}")

        for result in all_results:
            ttft_str = f"{result.median_ttft:.3f}" if result.median_ttft else "N/A"
            latency_str = f"{result.median_end_to_end_latency:.3f}" if result.median_end_to_end_latency else "N/A"
            print(f"{result.concurrency:8d} | {result.system_output_throughput:15.2f} | {result.response_rate:12.2f} | {ttft_str:>17} | {latency_str:>16}")

        # Peak 메트릭 계산
        max_throughput_result = max(all_results, key=lambda r: r.system_output_throughput)
        peak_system_throughput = max_throughput_result.system_output_throughput

        # Peak System Speed: 개별 쿼리의 최대 median output speed
        results_with_speed = [r for r in all_results if r.median_output_speed is not None]
        if results_with_speed:
            max_speed_result = max(results_with_speed, key=lambda r: r.median_output_speed)
            peak_system_speed = max_speed_result.median_output_speed
        else:
            peak_system_speed = 0

        print(f"\n{'='*60}")
        print(f"주요 성능 지표 (Artificial Analysis 형식)")
        print(f"{'='*60}")
        print(f"Peak System Throughput: {peak_system_throughput:.2f} tokens/s")
        if results_with_speed:
            print(f"\nPeak System Speed: {peak_system_speed:.2f} tokens/s")
        else:
            print(f"\nPeak System Speed: N/A")

        # JSON 저장
        if output_file:
            output_data = {
                "benchmark_config": {
                    "base_url": self.base_url,
                    "model_name": self.model_name,
                    "input_tokens": self.input_tokens,
                    "output_tokens": self.output_tokens,
                    "phase_duration": self.phase_duration,
                    "timestamp": datetime.now().isoformat()
                },
                "peak_metrics": {
                    "peak_system_throughput": peak_system_throughput,
                    "peak_system_throughput_concurrency": max_throughput_result.concurrency,
                    "peak_system_speed": peak_system_speed if results_with_speed else None,
                    "peak_system_speed_concurrency": max_speed_result.concurrency if results_with_speed else None
                },
                "results": [asdict(r) for r in all_results]
            }

            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)

            print(f"\n결과가 {output_file}에 저장되었습니다.")

        return all_results


async def main():
    parser = argparse.ArgumentParser(
        description='vLLM 하드웨어 성능 벤치마크 (Artificial Analysis 방법론 기반)'
    )
    parser.add_argument(
        '--base-url',
        type=str,
        default='http://172.30.1.58:8000',
        help='vLLM 서버 URL (기본값: http://localhost:8000)'
    )
    parser.add_argument(
        '--model',
        type=str,
        required=True,
        help='모델 이름 (예: openai/gpt-oss-120b)'
    )
    parser.add_argument(
        '--input-tokens',
        type=int,
        default=1000,
        help='입력 토큰 수 (기본값: 1000)'
    )
    parser.add_argument(
        '--output-tokens',
        type=int,
        default=1000,
        help='출력 토큰 수 (기본값: 1000)'
    )
    parser.add_argument(
        '--phase-duration',
        type=int,
        default=180,
        help='각 페이즈 시간 (초, 기본값: 180)'
    )
    parser.add_argument(
        '--concurrency',
        type=str,
        default='1,2,4,8,16,32,64,128,192,256',
        help='동시성 레벨 (쉼표 구분, 기본값: 1,2,4,8,16,32,64 이후 64씩 증가)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='hardware_benchmark_results.json',
        help='결과를 저장할 JSON 파일 경로'
    )
    parser.add_argument(
        '--api-key',
        type=str,
        default='EMPTY',
        help='API 키 (기본값: EMPTY)'
    )

    args = parser.parse_args()

    # 동시성 레벨 파싱
    concurrency_levels = [int(x.strip()) for x in args.concurrency.split(',')]

    # 벤치마크 실행
    benchmark = HardwareBenchmark(
        base_url=args.base_url,
        model_name=args.model,
        input_tokens=args.input_tokens,
        output_tokens=args.output_tokens,
        phase_duration=args.phase_duration,
        api_key=args.api_key
    )

    await benchmark.run_benchmark(
        concurrency_levels=concurrency_levels,
        output_file=args.output
    )


if __name__ == '__main__':
    asyncio.run(main())
