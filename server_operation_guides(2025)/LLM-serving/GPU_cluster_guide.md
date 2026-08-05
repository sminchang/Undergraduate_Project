# DGX Spark 2대 클러스터 연결 가이드
### 서빙 프레임워크 현황(25.11.17 기준)
2대 연결로 235b 이상 모델 로드를 목표로 할 때, fp8은 OOM으로 실패했다.  
하드웨어 상 spark는 fp4를 지원하지만, 서빙 프레임워크에서 아직 지원하지 않는다.  
- vllm 현황
    - vllm 0.10.2 버전부터 blackwell GPU에서 FP4, NVFP4 지원
    - SM100(datacenter Blackwell)에서만 불안정하게 지원
    - SM120(GeForce Blackwell, DGX Spark)에서 미지원
- trtllm 현황
    - 대형모델은 nvidia/Qwen3-235B-A22B-FP4가 유일하다.
    - 출처: https://build.nvidia.com/spark/trt-llm


# 네트워크 연결 작업
## 1. 작업 환경 구축
로컬에서 ssh로 두 시스템 연결하여 작업 환경 세팅  
- `ssh cginside19@spark-f9a5.local`
- `ssh cginside19@spark-1118.local`

## 2. 이더넷 연결
QSFP 연결 가이드: https://build.nvidia.com/spark/connect-two-sparks/stacked-sparks
#### 참고사항
  - enp1s0f0np0 | enP2p1s0f0np0: 안쪽 포트명
  - enp1s0f1np1 | enP2p1s0f1np1: 바깥쪽 포트명

## 3. GPU 통신 최적화
nccl v2.28.3 설치 가이드: https://build.nvidia.com/spark/nccl/stacked-sparks
#### 참고사항
"nvcr.io/nvidia/vllm:25.09-py3"에 포함된 nccl 버전은 v2.27.7인데, Blackwell-GPU에 대한 최적화는 nccl v2.28.3부터 지원한다.  
따라서 2.28.3 버전을 로컬 설치하고 도커 컨테이너 생성 시 nccl만 덮어쓰는 방식을 사용한다.


# 분산 처리 환경 구축
## vllm + ray-cluster 방식
#### Node 1 (Head 노드)
```bash
docker run -d \
  --name <container-name> \
  --gpus all \
  --ipc=host \
  --network host \
  -v /opt/nccl-2.28.3/build/lib:/usr/local/nccl/lib \
  -e LD_LIBRARY_PATH=/usr/local/nccl/lib:$LD_LIBRARY_PATH \
  -e NCCL_SOCKET_IFNAME=enp1s0f1np1 \
  -e GLOO_SOCKET_IFNAME=enp1s0f1np1 \
  -e NCCL_DEBUG=INFO \
  -v $HOME/.cache/huggingface:/root/.cache/huggingface \
  nvcr.io/nvidia/vllm:25.09-py3 \
  ray start --head --port=6379 --block
```

#### Node 2 (Worker 노드)
```bash
docker run -d \
  --name <container-name> \
  --gpus all \
  --ipc=host \
  --network host \
  -v /opt/nccl-2.28.3/build/lib:/usr/local/nccl/lib \
  -e LD_LIBRARY_PATH=/usr/local/nccl/lib:$LD_LIBRARY_PATH \
  -e NCCL_SOCKET_IFNAME=enp1s0f1np1 \
  -e GLOO_SOCKET_IFNAME=enp1s0f1np1 \
  -e NCCL_DEBUG=INFO \
  -v $HOME/.cache/huggingface:/root/.cache/huggingface \
  nvcr.io/nvidia/vllm:25.09-py3 \
  ray start --address='<node1-ip>:6379' --block
```

#### Node 1 (Head 노드)
```bash
## 연결 확인
docker exec <container-name> ray status
#Total Usage:
# 0.0/40.0 CPU
# 0.0/2.0 GPU
# 0B/219.01GiB memory
# 0B/19.00GiB object_store_memory

## model download
python3 -m venv venv
source venv/bin/activate
pip install huggingface_hub
python -c "from huggingface_hub import snapshot_download; snapshot_download('<model-name>')"

## Node 2 model copy
# 원격서버 접속 후: sudo chown -R $USER:$USER ~/.cache/huggingface
rsync -avz --progress ~/.cache/huggingface/hub/<model-path> 169.254.113.57:~/.cache/huggingface/hub/

## vllm serving
docker exec -it <container-name> bash

vllm serve <model-name> \
  ## 병렬 처리 옵션
  # --tensor-parallel-size ## 가중치를 레이어 내 tensor 단위로 분산 처리, 모든 GPU가 동시에 작업, 큰 오버헤드
    # --enable-expert-parallel ## MoE 활성화 옵션, tensor-parallel에서 전문가 단위로 분산 처리하도록 활성화
  # --pipeline-parallel-size ## 가중치를 레이어 단위로 분산 처리, GPU들이 순차적으로 작업, 작은 오버헤드
  # --data-parallel-size ## 모든 GPU에 모델을 개별 로드하고 엔드포인트만 공유함, 동시성 확장 용도
```



## trtllm + mpi 방식 
vllm 0.10.2 버전부터 blackwell GPU에서 FP4, NVFP4 지원  
SM100(datacenter Blackwell)에서만 불안정하게 지원  
SM120(GeForce Blackwell, DGX Spark)에서 미지원 (25.11.13 기준)  
따라서 FP4 양자화 모델 로드 시 trtllm 사용
#### Node 1 (Head 노드)
```bash
docker run -d \
    --name <container-name> \
    --gpus all \
    --ipc=host \
    --network host \
    -v /opt/nccl-2.28.3/build/lib:/usr/local/nccl/lib \
    -v $HOME/.cache/huggingface:/root/.cache/huggingface \
    -e LD_LIBRARY_PATH=/usr/local/nccl/lib:$LD_LIBRARY_PATH \
    -e NCCL_SOCKET_IFNAME=enp1s0f1np1 \
    -e GLOO_SOCKET_IFNAME=enp1s0f1np1 \
    nvcr.io/nvidia/tensorrt-llm/release:1.2.0rc2 \
    sleep infinity

# 컨테이너 접속
docker exec -it <container-name> bash

# SSHD 서버 실행, SSH 키 생성
apt-get update && apt-get install -y openssh-server
mkdir -p /var/run/sshd
echo "Port 2222" >> /etc/ssh/sshd_config
echo "PermitRootLogin yes" >> /etc/ssh/sshd_config
/usr/sbin/sshd
ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519

# 자기 id_ed25519 조회
cat ~/.ssh/id_ed25519.pub

# 상대방 key, ip 저장
echo "<destination-id_ed25519>" >> ~/.ssh/authorized_keys
ssh-keyscan -p 2222 -H <destination_ip> >> ~/.ssh/known_hosts
```

#### Node 2 (Worker 노드)
```bash
docker run -d \
    --name <container-name> \
    --gpus all \
    --ipc=host \
    --network host \
    -v /opt/nccl-2.28.3/build/lib:/usr/local/nccl/lib \
    -v $HOME/.cache/huggingface:/root/.cache/huggingface \
    -e LD_LIBRARY_PATH=/usr/local/nccl/lib:$LD_LIBRARY_PATH \
    -e NCCL_SOCKET_IFNAME=enp1s0f1np1 \
    -e GLOO_SOCKET_IFNAME=enp1s0f1np1 \
    nvcr.io/nvidia/tensorrt-llm/release:1.2.0rc2 \
    sleep infinity

# 컨테이너 접속
docker exec -it <container-name> bash

# SSHD 서버 실행, SSH 키 생성
apt-get update && apt-get install -y openssh-server
mkdir -p /var/run/sshd
echo "Port 2222" >> /etc/ssh/sshd_config
echo "PermitRootLogin yes" >> /etc/ssh/sshd_config
/usr/sbin/sshd
ssh-keygen -t ed25519 -N "" -f ~/.ssh/id_ed25519

# 자기 id_ed25519 조회
cat ~/.ssh/id_ed25519.pub

# 상대방 key, ip 저장
echo "<destination-id_ed25519>" >> ~/.ssh/authorized_keys
ssh-keyscan -p 2222 -H <destination_ip> >> ~/.ssh/known_hosts
```

#### Node 1 (Head 노드)
```bash
# MPI 호스트 파일 작성
cat > /root/hostfile << EOF
<node1_ip> slots=1
<node2_ip> slots=1
EOF

mpirun -n 2 \
        --hostfile /root/hostfile \
        --allow-run-as-root \
        --mca plm_rsh_args "-p 2222" \
        --mca btl_tcp_if_include enp1s0f1np1 \
        -x LD_LIBRARY_PATH=/usr/local/nccl/lib:$LD_LIBRARY_PATH \
        -x NCCL_SOCKET_IFNAME=enp1s0f1np1 \
        -x GLOO_SOCKET_IFNAME=enp1s0f1np1 \
        trtllm-llmapi-launch trtllm-serve <model-name> \
          --tp_size 2 \
          --trust_remote_code \
          --host 0.0.0.0 \
          --port 8000 \
          --kv_cache_free_gpu_memory_fraction 0.9 \
          --backend pytorch \
          --max_batch_size 64 \
          --max_num_tokens 32768 \
          --max_seq_len 131072
```














