# -*- coding: utf-8 -*-
REPOS = [
 ("open-contracting/ocdskit", 34, 26, 16, 9, "实测通过", "把多次发布（招标、候选、中标、合同）合并成一条记录，保留每次变更", "t3：28 条发布 → ocdskit compile 得到 28 条记录；西工大一条的中标金额和两个分项单价都保留在各自字段"),
 ("Ailln/cn2an", 32, 24, 16, 8, "实测通过", "中文大写/小写数字转阿拉伯数字，支持句内转换", "t3：5 个公告常见大写金额全部转对；本站 JS 解析器对同一组 5/5 一致"),
 ("open-contracting/standard", 32, 22, 14, 9, "实测通过", "OCDS 把 awards.value（整包）和 items.unit.value（单价）分在不同字段", "t3：用 1.1.5 版 release-schema 校验本站导出，首次 0/28 通过（缺 tender.id、空 items），修正后 28/28 通过"),
 ("OP-TED/eForms-SDK", 28, 22, 14, 9, "源码或文档可见", "欧盟 eForms 字段定义：合同价值、批次、框架协议上限分开", "CC-BY-4.0；看 TED 数据时用来查字段含义"),
 ("fedspendingtransparency/usaspending-api", 26, 22, 14, 10, "源码或文档可见", "区分 obligated（已承诺）与 potential（潜在总额）", "CC0-1.0；读美国合同金额时必须分清这两个"),
 ("scrapinghub/dateparser", 24, 22, 14, 10, "源码或文档可见", "多语言日期解析", "交付期限多为「合同签订后 N 日历日」，日期解析只能解决一部分"),
 ("jsvine/pdfplumber", 24, 20, 14, 10, "源码或文档可见", "从 PDF 表格里取单元格", "开标一览表、分项报价常在 PDF 附件里"),
 ("microsoft/markitdown", 22, 22, 14, 10, "源码或文档可见", "把 PDF/Word/Excel 转成 Markdown 再抽取", "附件格式杂时先统一成文本"),
 ("open-contracting/kingfisher-collect", 22, 24, 16, 5, "实测受限", "按平台写爬虫、统一输出 OCDS、断点续爬", "t3：依赖安装失败（psycopg2 需要 pg_config）；109 个爬虫文件里没有中国政府采购网、TED、SAM.gov 专用爬虫"),
 ("scrapy/scrapy", 18, 22, 14, 10, "源码或文档可见", "限速（DOWNLOAD_DELAY）、robots.txt 遵守、断点续爬", "如果以后要采集，必须开 ROBOTSTXT_OBEY 并设延迟"),
 ("opendatalab/MinerU", 22, 20, 14, 7, "源码或文档可见", "复杂 PDF 版面解析（表格、扫描件）", "Apache-2.0 附加条款，商用前看条款"),
 ("hankcs/HanLP", 20, 20, 12, 9, "源码或文档可见", "中文命名实体识别：机构名、地名", "可用来抽采购方/供应商名称"),
 ("Unstructured-IO/unstructured", 18, 20, 12, 10, "源码或文档可见", "多格式文档切块", "偏通用，中文公告需要再调"),
 ("OP-TED/ted-xml-data-converter", 22, 18, 10, 5, "源码或文档可见", "把 TED 旧 XML 转成 eForms", "最近提交 2024-10"),
 ("MindPetal/sam-search", 20, 18, 10, 6, "源码或文档可见", "调用 SAM.gov 机会搜索 API", "需要 SAM.gov API key，本站没有申请"),
 ("ABoeotian/CrawlerForCCGP", 26, 14, 8, 2, "源码或文档可见", "按关键词翻页抓中国政府采购网公告", "没有许可证文件，不能复用代码；只看字段思路"),
 ("kaii9/CCGP-Spider", 22, 12, 8, 1, "源码或文档可见", "先抓标题链接，再抓全文", "没有许可证文件；最近提交 2025-03"),
 ("petabyte-research/redflags", 18, 12, 8, 2, "源码或文档可见", "按规则给采购公告打风险标记", "最近提交 2017，只借思路"),
 ("pudo/ted", 14, 12, 6, 2, "源码或文档可见", "早期 TED 数据抓取", "最近提交 2015，已过时"),
 ("ONSBigData/ExtracTED", 14, 12, 6, 2, "源码或文档可见", "解析 TED XML", "最近提交 2017，已过时"),
]
PORT = ("open-contracting/standard", "最值得移植的是 OCDS 的字段分离：整包写在 awards[].value，分项单价写在 items[].unit.value，预算写在 planning.budget。数据结构本身就让「整包当单价」写不进去。本站台账导出 data/ocds-releases.json 用的就是这个结构，并用官方 schema 校验 28/28 通过。")
EXCLUDED = []
