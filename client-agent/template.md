# 矿权日报 — {{ date }}

> 生成日期：{{ generated_at }} | 关键词：{{ keywords | join(', ') or '无' }}

---

## 一、市场行情

{% if prices %}
| 品种 | 代码 | 最新价 | 日期 | 数据源 |
|------|------|--------|------|--------|
{% for p in prices %}
| {{ p.commodity }} | {{ p.symbol }} | {{ "%.2f"|format(p.price) if p.price else '—' }} | {{ p.date }} | {{ p.source }} |
{% endfor %}
{% else %}
> 本期无价格数据。
{% endif %}

---

## 二、新闻摘要

{% if news %}
{% for article in news %}
### {{ loop.index }}. {{ article.title }}

- **来源**：{{ article.source }}
- **日期**：{{ article.published_at }}
- **标签**：{{ article.tags | join(', ') if article.tags else '无' }}
- **链接**：[原文]({{ article.url }})

> {{ article.summary | truncate(300) }}

{% endfor %}
{% else %}
> 本期无新闻数据。
{% endif %}

---

## 三、储量数据

{% if pdf_reports %}
{% for report in pdf_reports %}
{% if report.success and report.tables %}
{% for table in report.tables %}
### 表格 {{ loop.index }}（第 {{ table.page }} 页）

| {{ table.headers | join(' | ') }} |
|{% for h in table.headers %}------|{% endfor %}
{% for row in table.rows %}
| {{ row.values() | join(' | ') }} |
{% endfor %}

{% endfor %}
{% elif report.success and report.text %}
> {{ report.text | truncate(500) }}
{% else %}
> PDF 解析未获取到有效数据：{{ report.error or '未知错误' }}
{% endif %}
{% endfor %}
{% else %}
> 本期无储量报告数据。
{% endif %}

---

## 四、风险提示

- 本报告数据来源于公开市场信息，仅供参考，不构成投资建议。
- 新闻内容来自第三方信源，未经验证，可能存在偏差或延迟。
- 储量数据引用自 NI 43-101 / JORC 等技术报告，实际开采结果可能存在差异。
- 价格数据反映的是期货/现货市场报价，与实际交易价格可能存在偏差。

{% if errors %}
---

## 五、数据获取异常

以下数据源在本次获取中失败，相关内容已标注为"无数据"：

{% for e in errors %}
- **{{ e.label | upper }}**（{{ e.server or '' }}:{{ e.port or '' }}）— {{ e.error }}
{% endfor %}
{% endif %}

---

*本报告由矿权日报 Agent 自动生成。*