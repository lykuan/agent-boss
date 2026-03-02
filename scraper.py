"""
Boss 直聘岗位抓取脚本（参数化版本）
基于原有的 main.py，添加命令行参数支持
"""

from DrissionPage import ChromiumPage
import csv
import time
import json
import random
from datetime import datetime
import argparse

# 城市代码映射
CITY_CODES = {
    '北京': '101010100',
    '上海': '101020100',
    '深圳': '101280600',
    '广州': '101280100',
    '杭州': '101210100',
    '成都': '101270100',
    '武汉': '101200100',
    '西安': '101110100',
    '南京': '101190100',
    '苏州': '101190400',
}

def get_city_code(city_input):
    """获取城市代码，支持输入代码或城市名"""
    if city_input in CITY_CODES.values():
        return city_input
    return CITY_CODES.get(city_input, '101270100')  # 默认成都

def scrape_jobs(query='AI工程师', city='北京', max_pages=11, output_prefix='jobs'):
    """
    抓取 Boss 直聘岗位信息

    Args:
        query: 搜索关键词
        city: 城市名称或代码
        max_pages: 最大抓取页数
        output_prefix: 输出文件前缀

    Returns:
        str: 生成的CSV文件路径
    """
    dp = ChromiumPage()

    city_code = get_city_code(city)
    url = f'https://www.zhipin.com/web/geek/jobs?city={city_code}&query={query}'

    # 创建带时间戳的CSV文件名
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    csv_filename = f'{output_prefix}_{query}_{timestamp}.csv'

    print(f'开始抓取：关键词="{query}", 城市={city}({city_code}), 最大页数={max_pages}')
    print(f'输出文件：{csv_filename}')
    print('-' * 50)

    # 创建CSV文件
    with open(csv_filename, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        # 写入表头（只包含三个字段）
        writer.writerow(['职位名称', '公司名称', '岗位描述'])

        # 用于记录已处理的职位ID
        processed_job_ids = set()

        page = 0
        total_jobs = 0

        while page < max_pages:
            page += 1
            print(f'\n========== 获取第{page}页数据 ==========')

            # 第一页：先访问页面，其他页：先滚动
            if page == 1:
                dp.listen.start('joblist')
                dp.get(url)
                time.sleep(3)
            else:
                # 先启动监听器，再滚动
                dp.listen.start('joblist')
                print('滚动到底部加载下一页...')
                dp.scroll.to_bottom()
                time.sleep(2)

            # 等待捕获请求
            resp = dp.listen.wait(timeout=10)

            # 检查是否捕获到请求
            if not resp or resp is False:
                print(f'没有捕获到请求')
                break

            print(f'捕获请求: {resp.request.url}')

            # 解析响应
            json_data = resp.response.body

            # 检查数据结构
            if not isinstance(json_data, dict):
                print(f'响应不是dict类型')
                continue

            if 'zpData' not in json_data:
                print(f'响应中没有zpData')
                continue

            job_list = json_data['zpData'].get('jobList', [])
            has_more = json_data['zpData'].get('hasMore', True)

            # 过滤掉已处理的职位
            new_jobs = [job for job in job_list if job.get('encryptJobId') not in processed_job_ids]

            if not new_jobs:
                print(f'没有新数据（共{len(job_list)}条）')
                if not has_more:
                    print('没有更多数据了，停止爬虫')
                    break
                continue

            print(f'获取到 {len(new_jobs)} 条新职位，hasMore: {has_more}')

            # 提取并写入岗位信息（只提取三个字段）
            for idx, job in enumerate(new_jobs):
                job_name = job.get('jobName', '')
                brand_name = job.get('brandName', '')
                job_id = job.get('encryptJobId', '')

                # 标记为已处理
                processed_job_ids.add(job_id)

                # 随机延时
                time.sleep(random.uniform(1.5, 3))

                # 进入详情页获取岗位描述
                detail_url = f'https://www.zhipin.com/job_detail/{job_id}'
                dp.get(detail_url)
                time.sleep(random.uniform(1.5, 2.5))

                # 获取岗位描述
                desc_elem = dp.ele('css: .job-sec-text', timeout=3)
                job_desc = desc_elem.text if desc_elem else ''

                # 打印岗位信息
                print(f'\n[{idx+1}/{len(new_jobs)}] {job_name} - {brand_name}')
                print(f'描述: {job_desc[:80]}...' if len(job_desc) > 80 else f'描述: {job_desc}')

                # 写入CSV（只写入三个字段）
                writer.writerow([job_name, brand_name, job_desc])
                f.flush()

                # 返回列表页
                dp.back()
                time.sleep(random.uniform(1, 2))

            total_jobs += len(new_jobs)
            print(f'\n第{page}页已保存，本页{len(new_jobs)}条，累计{total_jobs}条')

            # 检查是否还有更多数据
            if not has_more:
                print('没有更多数据了，停止爬虫')
                break

            # 每页之间休息
            time.sleep(random.uniform(2, 3))

    print(f'\n{"=" * 50}')
    print(f'✅ 抓取完成！')
    print(f'📊 共抓取 {total_jobs} 个岗位')
    print(f'💾 数据已保存到：{csv_filename}')
    print(f'{"=" * 50}')

    return csv_filename


def main():
    parser = argparse.ArgumentParser(description='Boss 直聘岗位抓取工具（基于原有main.py改造）')
    parser.add_argument('--query', type=str, default='AI工程师', help='搜索关键词（默认：AI工程师）')
    parser.add_argument('--city', type=str, default='北京', help='城市名称或代码（默认：北京）')
    parser.add_argument('--pages', type=int, default=11, help='抓取页数（默认：11）')
    parser.add_argument('--output', type=str, default='jobs', help='输出文件前缀（默认：jobs）')

    args = parser.parse_args()

    scrape_jobs(
        query=args.query,
        city=args.city,
        max_pages=args.pages,
        output_prefix=args.output
    )


if __name__ == "__main__":
    main()
