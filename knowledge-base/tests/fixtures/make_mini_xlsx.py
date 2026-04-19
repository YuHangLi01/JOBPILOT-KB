"""Helper script to generate mini_zhilian.xlsx for tests."""
from pathlib import Path

here = Path(__file__).parent

try:
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws.append(["企业名称", "招聘岗位", "工作城市", "职位描述", "初级分类", "招聘发布日期"])
    rows = [
        ("阿里巴巴", "前端开发工程师", "杭州",
         "岗位职责：负责公司前端产品的开发和维护，参与需求评审和技术方案设计，解决复杂前端问题，"
         "与后端工程师协作完成产品迭代。任职要求：熟练掌握HTML/CSS/JavaScript，熟悉React或Vue框架。",
         "计算机软件", "2025-01-10"),
        ("腾讯", "产品经理", "深圳",
         "岗位职责：负责产品功能规划和设计，输出PRD文档，跟踪产品迭代进度，分析用户数据，优化产品体验。"
         "任职要求：3年以上产品经理经验，良好的逻辑分析能力。",
         "产品", "2025-02-15"),
        ("字节跳动", "UI设计师", "北京",
         "岗位职责：负责公司产品界面设计，包括视觉规范制定、交互设计优化、多端适配设计。"
         "任职要求：熟练使用Figma/Sketch等设计工具，有移动端设计经验。",
         "设计", "2025-03-01"),
    ]
    for row in rows:
        ws.append(row)
    wb.save(here / "mini_zhilian.xlsx")
    print("Created mini_zhilian.xlsx")
except ImportError:
    print("openpyxl not available, skipping xlsx fixture")

if __name__ == "__main__":
    pass
