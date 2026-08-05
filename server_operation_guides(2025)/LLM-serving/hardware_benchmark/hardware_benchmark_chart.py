import json
import sys
import matplotlib.pyplot as plt  # pip install matplotlib 3.10.7
import seaborn as sns # pip install seaborn 0.13.2

# 모델별 색상 팔레트
MODEL_COLORS = ['#16A34A', '#F59E0B', '#DC2626', '#3B82F6', '#14B8A6', '#9333EA']

def create_dual_axis_chart(file_paths, y1_metric, y1_label, y2_metric, y2_label, title, output_filename, save_transparent=False):
    """
    범용 듀얼 Y축 차트 생성 함수.
    
    :param file_paths: JSON 파일 경로 리스트
    :param y1_metric: 왼쪽 Y축 데이터 키 (e.g., 'system_output_throughput')
    :param y1_label: 왼쪽 Y축 레이블 (e.g., 'System Output Throughput (tokens/s)')
    :param y2_metric: 오른쪽 Y축 데이터 키 (e.g., 'median_output_speed')
    :param y2_label: 오른쪽 Y축 레이블 (e.g., 'Median Output Speed (tokens/s)')
    :param title: 차트 제목
    :param output_filename: 저장할 파일 이름
    :param save_transparent: 배경 투명 여부
    """
    # 1. 스타일 및 차트 기본 설정
    sns.set_style("whitegrid")
    fig, ax1 = plt.subplots(figsize=(14, 8))
    fig.patch.set_facecolor('white')
    ax1.set_facecolor('white')
    ax2 = ax1.twinx()

    # 2. 파일 리스트를 순회하며 각 모델 데이터 그리기
    for i, file_path in enumerate(file_paths):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"오류: '{file_path}' 처리 중 문제 발생. ({e})")
            continue

        results = data.get('results', [])
        peak_metrics = data.get('peak_metrics', {})
        model_name_full = data.get('benchmark_config', {}).get('model_name', file_path)
        model_name_short = model_name_full.split('/')[-1]

        if not results:
            continue

        concurrency = [r['concurrency'] for r in results]
        y1_values = [r[y1_metric] for r in results]
        y2_values = [r[y2_metric] for r in results]
        x_indices = range(len(concurrency))
        
        model_color = MODEL_COLORS[i % len(MODEL_COLORS)]

        # 왼쪽 Y축 (실선)
        sns.lineplot(x=x_indices, y=y1_values, color=model_color, linewidth=2.5, ax=ax1,
                     marker='o', markersize=9, markerfacecolor='white', markeredgewidth=2, markeredgecolor=model_color,
                     label=f'{model_name_short} - {y1_metric}', legend=False)

        # 오른쪽 Y축 (점선)
        sns.lineplot(x=x_indices, y=y2_values, color=model_color, linewidth=2.5, ax=ax2, linestyle='--',
                     marker='s', markersize=8, markerfacecolor=model_color,
                     label=f'{model_name_short} - {y2_metric}', legend=False)
        
        # 'throughput' 와 'speed' 차트일 경우에만 Peak 값 표시
        if y1_metric == 'system_output_throughput' and peak_metrics:
            peak_color = '#EAB308'
            peak_throughput_idx = concurrency.index(peak_metrics['peak_system_throughput_concurrency'])
            ax1.scatter(peak_throughput_idx, peak_metrics['peak_system_throughput'], color=peak_color, s=150, zorder=10, edgecolors='black', linewidth=0.5)
            
            peak_speed_idx = concurrency.index(peak_metrics['peak_system_speed_concurrency'])
            ax2.scatter(peak_speed_idx, peak_metrics['peak_system_speed'], color=peak_color, s=150, zorder=10, edgecolors='black', linewidth=0.5)
        
        if i == 0:
            ax1.set_xticks(x_indices)
            ax1.set_xticklabels(concurrency, rotation=45, ha='right')

    # 3. 축 레이블 및 눈금
    text_color = '#333333'
    ax1.set_xlabel('Concurrency', fontsize=12, color=text_color)
    ax1.set_ylabel(y1_label, fontsize=12, color=text_color)
    ax1.tick_params(axis='both', labelcolor=text_color)
    ax2.set_ylabel(y2_label, fontsize=12, color=text_color)
    ax2.tick_params(axis='y', labelcolor=text_color)
    ax2.grid(False)

    # 4. 통합 범례
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    plt.subplots_adjust(bottom=0.2)
    fig.legend(h1 + h2, l1 + l2, loc='lower center', bbox_to_anchor=(0.5, 0.02),
               facecolor='white', edgecolor='lightgray', labelcolor=text_color, ncol=2, fontsize=11)

    # 5. 제목, 저장, 표시
    plt.title(title, fontsize=16, color='black', pad=20)
    
    plt.savefig(output_filename, dpi=150, transparent=save_transparent)
    print(f"차트가 '{output_filename}' 파일로 저장되었습니다.")


if __name__ == '__main__':
    model_files = ['oss120b_high_h200.json', 'oss120b_high_h100.json', 'oss120b_high_spark.json']
    if len(sys.argv) > 1:
        model_files = sys.argv[1:]
        
    # --- 첫 번째 차트: Throughput and Speed ---
    create_dual_axis_chart(
        file_paths=model_files,
        y1_metric='system_output_throughput',
        y1_label='System Output Throughput (tokens/s)',
        y2_metric='median_output_speed',
        y2_label='Median Output Speed (tokens/s)',
        title='Throughput and Speed vs. Concurrency',
        output_filename='chart_throughput_speed.png'
    )
    
    # --- 두 번째 차트: Response Rate and Latency ---
    create_dual_axis_chart(
        file_paths=model_files,
        y1_metric='response_rate',
        y1_label='Response Rate (%)',
        y2_metric='median_end_to_end_latency',
        y2_label='Median End-to-End Latency (s)',
        title='Response Rate and Latency vs. Concurrency',
        output_filename='chart_response_latency.png'
    )