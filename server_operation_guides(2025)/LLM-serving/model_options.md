# openai/gpt-oss-120b
- MoE 모델, "Safetensors" 포맷, "mxfp4" 양자화 버전으로 공개
- pipeline-parallel 옵션을 지원하지 않는다.

```bash
# Harmony_format(vocab file) 수동 설치
mkdir -p $HOME/.cache/tiktoken_encodings
cd $HOME/.cache/tiktoken_encodings
wget https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken
wget https://openaipublic.blob.core.windows.net/encodings/cl100k_base.tiktoken

# trtllm
docker run -d --gpus all --ipc=host \
  --name oss-120b \
  --restart=unless-stopped \
  -v $HOME/.cache/huggingface:/root/.cache/huggingface \
  -v $HOME/.cache/tiktoken_encodings:/root/.cache/tiktoken_encodings \
  -p 8000:8000 \
  -e TIKTOKEN_ENCODINGS_BASE=/root/.cache/tiktoken_encodings \
  -e HF_HUB_OFFLINE=1 \
  nvcr.io/nvidia/tensorrt-llm/release:1.2.0rc6 \
  trtllm-serve openai/gpt-oss-120b \
    --tp_size 1 \
    --trust_remote_code \
    --host 0.0.0.0 \
    --port 8000 \
    --kv_cache_free_gpu_memory_fraction 0.9 \
    --backend pytorch \
    --max_batch_size 256 \
    --max_num_tokens 32768 \
    --max_seq_len 131072

# vllm
docker run -d --gpus all --ipc=host \
  --name oss-120b \
  --restart=unless-stopped \
  -v $HOME/.cache/huggingface:/root/.cache/huggingface \
  -v $HOME/.cache/tiktoken_encodings:/root/.cache/tiktoken_encodings \
  -p 8000:8000 \
  -e VLLM_API_KEY="$<api-key-name>" \
  -e TIKTOKEN_ENCODINGS_BASE=/root/.cache/tiktoken_encodings \
  nvcr.io/nvidia/vllm:25.09-py3 \
  vllm serve openai/gpt-oss-120b \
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


## vllm - hardware limit fp8
docker run -d --gpus all --ipc=host \
  --name oss-120b \
  --restart=unless-stopped \
  -v $HOME/.cache/huggingface:/root/.cache/huggingface \
  -v $HOME/.cache/tiktoken_encodings:/root/.cache/tiktoken_encodings \
  -p 8000:8000 \
  -e VLLM_API_KEY="$<api-key-name>" \
  -e VLLM_ATTENTION_BACKEND=TRITON_ATTN_VLLM_V1 \
  -e TORCH_CUDA_ARCH_LIST="8.9" \
  -e TIKTOKEN_ENCODINGS_BASE=/root/.cache/tiktoken_encodings \
  -e HF_HUB_OFFLINE=1 \
  nvcr.io/nvidia/vllm:25.09-py3 \
  vllm serve openai/gpt-oss-120b \
    --host 0.0.0.0 \
    --port 8000 \
    --tensor-parallel-size 2 \
    --trust-remote-code \
    --gpu-memory-utilization 0.9 \
    --async-scheduling \
    --no-enable-prefix-caching \
    --max-num-seqs 16 \
    --max-num-batched-tokens 16384 \
    --max-model-len 32768
```

### reasoning_effort 옵션

#### 1. 모델 로드 시 초기화
```bash
ls ~/.cache/huggingface/hub/models--openai--gpt-oss-120b/snapshots/
# commit hash: b5c939de8f754692c1647ca79fbf85e8c1e70f8a

nano ~/.cache/huggingface/hub/models--openai--gpt-oss-120b/snapshots/<commit-hash>/chat_template.jinja
#    {%- if reasoning_effort is not defined %}
#        {%- set reasoning_effort = "medium" %}
                                  ## medium -> low or high

```
#### 2. API 요청마다 설정
초기화된 설정보다 높은 우선순위  
low, medium, high 중 선택
```bash
## 범용 엔드포인트
curl -X POST 'http://<host>:8000/v1/chat/completions' \
  -H 'Content-Type: application/json' \
#  -H 'Authorization: Bearer <api-key>' \
  -d '{
    "model": "openai/gpt-oss-120b",
    "messages": [
      {"role": "user", "content": "개와 고양이의 차이가 뭐야?"}
    ],
    "temperature": 0.7,
    "max_tokens": 1024,
    "stream": false
    "chat_template_kwargs": {
      "reasoning_effort": "medium"
    }
  }'

## reasoning 모델용 엔드포인트
curl -X POST 'http://<host>:8000/v1/responses' \
  -H 'Content-Type: application/json' \
#  -H 'Authorization: Bearer <api-key>' \
  -d '{
    "model": "openai/gpt-oss-120b",
    "input": "개와 강아지의 차이가 뭐야?",
    "temperature": 0.7,
    "max_output_tokens": 1024,
    "reasoning": {
      "effort": "medium"
    }
  }'
```


# nvidia/Qwen3-235B-A22B-FP4
- vllm에서 지원하지 않고 trtllm에서만 지원한다.
- trtllm도 nvidia 버전 외에 지원하지 않는다.  
(dgx-spark에서의 테스트는 GPU_cluster_guide.md 참고)

### reasoning flag 옵션
- 해당 모델은 기본적으로 응답에 think 태그를 남긴다.
- 태그만 비활성화할 수 없고 reasoning 자체를 비활성화해야 한다.
#### 1. 모델 로드 시 초기화
```bash
nano ~/.cache/huggingface/hub/models--nvidia--Qwen3-235B-A22B-FP4/snapshots/<commit-hash>/tokenizer_config.json

## chat_template 마지막 부분에 다음 설정 추가
# "chat_template": {
#	...
# 	{{- '<think>\\n\\n</think>\\n\\n' }}\n    {%- endif %}\n{%- endif %}",
```

#### 2. API 요청마다 설정
```bash
curl -X 'POST' \
  'http://172.30.1.58:8000/v1/chat/completions' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"개와 강아지의 차이가 뭐야?"}],
      "chat_template_kwargs":{"enable_thinking":false}}'
Request URL
```





