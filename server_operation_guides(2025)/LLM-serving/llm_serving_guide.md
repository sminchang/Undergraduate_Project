# llm-serving

## lm-model download
```bash
# 1. 로그 저장 + 백그라운드
nohup huggingface-cli download <model-name> \
  --local-dir-use-symlinks False \
  > /tmp/download_<model-name>.log 2>&1 &

# 2. 로그 실시간 확인
tail -f /tmp/download_<model-name>.log
```

## serving framework
대부분의 프레임워크가 로컬 빌드 시 호환성 오류가 잦아 docker로 환경 구축  
(python>=3.11(vllm 호환성), vllm>=0.10(0.11 불안정), trtllm/vllm(nvidia driver 580+, cuda 13.0+))

### vllm
```bash
## nvcr.io/nvidia/vllm:25.10-py3에서 호환성 이슈

# api key 생성
python3 -c 'import secrets; print("sk-" + secrets.token_urlsafe(32))'
## api-key-value에 실행결과 복사
export <api-key-name>="<api-key-value>"

# serving
docker run -d --gpus all --ipc=host \
  --name <container-name> \
  --restart=unless-stopped \
  -v $HOME/.cache/huggingface:/root/.cache/huggingface \
  -p 8000:8000 \
  -e VLLM_API_KEY="$<api-key-name>" \
  -e HF_HUB_OFFLINE=1 \
  nvcr.io/nvidia/vllm:25.09-py3 \
  vllm serve <lm-model-name> \
    --host 0.0.0.0 \
    --port 8000 \
    --tensor-parallel-size 1 \
    --trust-remote-code \
    --gpu-memory-utilization 0.9 \
    --async-scheduling \
    --no-enable-prefix-caching \
    --enable-chunked-prefill \
    --max-num-seqs 256 \
    --max-num-batched-tokens 32768 \
    --max-model-len 131072

# 로그 확인
docker logs -f --tail 50 <container-name> 
```

### trtllm
```bash
## API key not supported

docker run -d --gpus all --ipc=host \
  --name <container-name> \
  --restart=unless-stopped \
  -v $HOME/.cache/huggingface:/root/.cache/huggingface \
  -p 8000:8000 \
  -e HF_HUB_OFFLINE=1 \
  nvcr.io/nvidia/tensorrt-llm/release:1.2.0rc6 \
  trtllm-serve <lm-model-name> \
    --tp_size 1 \
    --trust_remote_code \
    --host 0.0.0.0 \
    --port 8000 \
    --kv_cache_free_gpu_memory_fraction 0.9 \
    --backend pytorch \
    --max_batch_size 256 \
    --max_num_tokens 32768 \
    --max_seq_len 131072

# 로그 확인
docker logs -f --tail 50 <container-name> 
```

## curl test
```bash
## 범용 엔드포인트
curl -X POST 'http://<host>:8000/v1/chat/completions' \
  -H 'Content-Type: application/json' \
#  -H 'Authorization: Bearer <api-key>' \
  -d '{
    "model": "<model-name>",
    "messages": [
      {"role": "user", "content": "<context>"}
    ],
    "temperature": 0.7,
    "max_tokens": 1024,
    "stream": false
  }'

## reasoning 모델용 엔드포인트
curl -X POST 'http://<host>:8000/v1/responses' \
  -H 'Content-Type: application/json' \
#  -H 'Authorization: Bearer <api-key>' \
  -d '{
    "model": "<model-name>",
    "input": "<context>",
    "temperature": 0.7,
    "max_output_tokens": 1024
  }'
```


# llm serving benchmark

## API benchmark (Artificial Analysis)
rule: https://artificialanalysis.ai/methodology/performance-benchmarking  
##### rule 변경사항
  - 72시간동안 3시간 간격으로 수집 후 평균 측정 -> localhost 환경이므로 8회 연속 테스트 후 평균 측정  
  - median Output token throughput 측정 -> vllm bench 결과 제한으로, mean Output token throughput으로 대체  
  - OpenAI's tiktoken library (o200k_base)를 기준으로 토큰량 계산 -> 편의상 각 모델 토크나이저 기준으로 토큰량 계산  
##### 측정항목  
  - 8회 테스트 평균 (Mean) Output token throughput/s
  - 8회 테스트 평균 Median TTFT(s)
  - 8회 테스트 평균 Median TPOT(s)
  - 8회 테스트 평균 end to end response time(s)

#### vllm
```bash
#   --random-input-len 1172 \
vllm bench serve \
    --model <model-name> \
    --backend openai \
    --base-url http://localhost:8000 \
    --ignore-eos \
    --random-input-len 1000 \
    --random-output-len 1000 \
    --num-prompts 1
    --temperature 0 \
    --top-p 1
```

#### trtllm
```bash
python -m tensorrt_llm.serve.scripts.benchmark_serving \
    --model <model-name> \
    --backend openai \
    --base-url http://localhost:8000 \
    --dataset-name "random" \
    --ignore-eos \
    --random-input-len 1000 \
    --random-output-len 1000 \
    --random-ids \
    --num-prompts 1 \
    --temperature 0 \
    --top-p 1
```

## hardware benchmark (Artificial Analysis)
rule: https://artificialanalysis.ai/methodology/system-and-hardware-benchmarking  
64의 인수 및 배수 단위로 동시 요청 설정, 3분간 동시 요청 수 유지하며 측정  
##### 측정항목  
  - 동시성별 system_output_throughput (mean)
  - 동시성별 median_end_to_end_latency(s)
  - 동시성별 median_output_speed(/s)
  - 동시성별 response_rate(%)

1. 벤치마크 측정  
    - https://github.com/sminchang/server_operation_guides/blob/f33fb2cc639de64028e3b025f626b3e1a4cae5c4/LLM-guide/hardware_benchmark/hardware_benchmark.py
2. 측정결과로 차트 생성  
    - https://github.com/sminchang/server_operation_guides/blob/64a42aab0fd2fe41a9bc0518174c848a088d72bb/LLM-guide/hardware_benchmark/hardware_benchmark_chart.py










