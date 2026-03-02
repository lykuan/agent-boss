import csv
import random
import time
from datetime import datetime

from DrissionPage import ChromiumPage


def main():
    dp = ChromiumPage()

    # Boss直聘北京AI工程师岗位URL
    url = r"https://www.zhipin.com/web/geek/jobs?city=101010100&query=AI工程师"

    # 创建带时间戳的CSV文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_filename = f"beijing_ai_engineer_jobs_{timestamp}.csv"

    # 创建CSV文件
    with open(csv_filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        # 写入表头 - 增加了更多字段
        writer.writerow(
            [
                "职位名称",
                "公司名称",
                "薪资范围",
                "地区",
                "经验要求",
                "学历要求",
                "公司规模",
                "公司行业",
                "岗位描述",
                "发布时间",
                "抓取时间",
            ]
        )

        # 用于记录已处理的职位ID
        processed_job_ids = set()

        page = 0
        while page < 11:
            page += 1
            print(f"\n========== 获取第{page}页数据 ==========")

            # 第一页：先访问页面，其他页：先滚动
            if page == 1:
                dp.listen.start("joblist")
                dp.get(url)
                time.sleep(3)
            else:
                # 先启动监听器，再滚动
                dp.listen.start("joblist")
                print("滚动到底部加载下一页...")
                dp.scroll.to_bottom()
                time.sleep(2)

            # 等待捕获请求
            resp = dp.listen.wait(timeout=10)

            # 检查是否捕获到请求
            if not resp or resp is False:
                print("没有捕获到请求")
                break

            print(f"捕获请求: {resp.request.url}")

            # 解析响应
            json_data = resp.response.body

            # 检查数据结构
            if not isinstance(json_data, dict):
                print("响应不是dict类型")
                continue

            if "zpData" not in json_data:
                print("响应中没有zpData")
                continue

            job_list = json_data["zpData"].get("jobList", [])
            has_more = json_data["zpData"].get("hasMore", True)

            # 过滤掉已处理的职位
            new_jobs = [
                job
                for job in job_list
                if job.get("encryptJobId") not in processed_job_ids
            ]

            if not new_jobs:
                print(f"没有新数据（共{len(job_list)}条）")
                if not has_more:
                    print("没有更多数据了，停止爬虫")
                    break
                continue

            print(f"获取到 {len(new_jobs)} 条新职位，hasMore: {has_more}")

            # 提取并写入岗位信息
            for idx, job in enumerate(new_jobs):
                job_name = job.get("jobName", "")
                brand_name = job.get("brandName", "")
                salary = job.get("salaryDesc", "")  # 薪资范围
                area = job.get("areaDistricts", "")  # 地区
                if area:
                    area = ",".join([a.get("name", "") for a in area])
                experience = job.get("jobExperience", "")  # 经验要求
                degree = job.get("jobDegree", "")  # 学历要求
                brand_scale = job.get("brandScaleName", "")  # 公司规模
                brand_industry = job.get("brandIndustry", "")  # 公司行业
                job_id = job.get("encryptJobId", "")
                create_time = job.get("createTime", "")  # 发布时间

                # 标记为已处理
                processed_job_ids.add(job_id)

                # 随机延时
                time.sleep(random.uniform(1.5, 3))

                # 进入详情页获取岗位描述
                detail_url = f"https://www.zhipin.com/job_detail/{job_id}"
                dp.get(detail_url)
                time.sleep(random.uniform(1.5, 2.5))

                # 获取岗位描述
                desc_elem = dp.ele("css: .job-sec-text", timeout=3)
                job_desc = desc_elem.text if desc_elem else ""

                # 当前抓取时间
                scrape_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                # 打印岗位信息
                print(
                    f"\n[{idx + 1}/{len(new_jobs)}] {job_name} - {brand_name}"
                )
                print(
                    f"薪资: {salary} | 地区: {area} | 经验: {experience} | 学历: {degree}"
                )
                print(f"公司规模: {brand_scale} | 行业: {brand_industry}")
                print(
                    f"描述: {job_desc[:100]}..."
                    if len(job_desc) > 100
                    else f"描述: {job_desc}"
                )

                # 写入CSV
                writer.writerow(
                    [
                        job_name,
                        brand_name,
                        salary,
                        area,
                        experience,
                        degree,
                        brand_scale,
                        brand_industry,
                        job_desc,
                        create_time,
                        scrape_time,
                    ]
                )
                f.flush()

                # 返回列表页
                dp.back()
                time.sleep(random.uniform(1, 2))

            print(f"\n第{page}页已保存，共{len(new_jobs)}条")

            # 检查是否还有更多数据
            if not has_more:
                print("没有更多数据了，停止爬虫")
                break

            # 每页之间休息
            time.sleep(random.uniform(2, 3))

    print(f"\n数据已保存到 {csv_filename}")
    return csv_filename


if __name__ == "__main__":
    main()
