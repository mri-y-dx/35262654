import feedparser
import requests
from bs4 import BeautifulSoup
from openai import OpenAI

# =========================
# LM Studio接続
# =========================
client = OpenAI(
    base_url="http://localhost:1234/v1",
    api_key="not-needed"
)

# =========================
# データソース
# =========================
sources = {
    "BIS": "https://www.bis.org/doclist/all_pressrels.rss",
    "SEC": "https://www.sec.gov/news/pressreleases.rss",
    "ESMA": "https://www.esma.europa.eu/press-news/esma-news/rss.xml",
    "FCA": "https://www.fca.org.uk/news/rss.xml",
    "FRB": "https://www.federalreserve.gov/feeds/press_all.xml",
    "ECB": "https://www.ecb.europa.eu/rss/press.html",
    "IMF": "https://www.imf.org/en/News/rss",
    "CFTC": "https://www.cftc.gov/PressRoom/PressReleases/rss.xml",
    "MAS": "https://www.mas.gov.sg/rss",
    "QuantCollege": "https://quantcollege.net/feed"
}

# =========================
# Collector
# =========================
def collect_articles(limit=2):
    articles = []

    for source_name, rss_url in sources.items():
        feed = feedparser.parse(rss_url)

        for entry in feed.entries[:limit]:
            articles.append({
                "source": source_name,
                "title": entry.title,
                "url": entry.link
            })

    return articles

# =========================
# 本文取得
# =========================
def fetch_content(url):
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; AI-Reg-Research/1.0)"
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        content = soup.find("div", {"class": "content"})
        if content:
            return content.get_text()

        return soup.get_text()

    except:
        return ""

# =========================
# Analyzer
# =========================
def analyze(text):
    input_text = text[:3000]

    response = client.chat.completions.create(
        model="local-model",
        messages=[
            {
                "role": "system",
                "content": """
あなたは金融リスクアナリストです。

以下の文章について：
1. AI関連の内容を抽出
2. リスク分類

カテゴリ：
- モデルリスク
- 信用リスク
- 市場リスク
- カウンターパーティーリスク
- オペレーショナルリスク
- AI規制

出力形式：
カテゴリ：
要約：
"""
            },
            {"role": "user", "content": input_text}
        ]
    )

    return response.choices[0].message.content

# =========================
# Validator
# =========================
def validate(text, analysis):
    response = client.chat.completions.create(
        model="local-model",
        messages=[
            {
                "role": "system",
                "content": """
あなたは金融規制の検証者です。

分析結果が妥当か確認してください。

観点：
- 元文との整合性
- 誤解の有無

OK / NG と理由を答えてください。
"""
            },
            {
                "role": "user",
                "content": f"""
元文：
{text[:1000]}

分析：
{analysis}
"""
            }
        ]
    )

    return response.choices[0].message.content

# =========================
# レポート生成（パワポ風）
# =========================
def design_report(results):

    categories = {
        "モデルリスク": [],
        "信用リスク": [],
        "市場リスク": [],
        "カウンターパーティーリスク": [],
        "オペレーショナルリスク": [],
        "AI規制": []
    }

    for r in results:
        for cat in categories.keys():
            if cat in r["analysis"]:
                categories[cat].append(r)

    report = "■ グローバルAI規制レポート\n\n"

    report += "【全体サマリ】\n"
    report += "- 各国でAI規制の議論が進行\n\n"

    for cat, items in categories.items():
        if not items:
            continue

        report += f"【{cat}】\n"

        for item in items:
            report += f"- [{item['source']}] {item['title']}\n"
            report += f"  🔗 {item['url']}\n"

        report += "\n"

    report += "【示唆】\n"
    report += "- AIガバナンス強化の流れ\n"
    report += "- モデルリスク管理の重要性増加\n"

    return report

# =========================
# HTML出力
# =========================
def save_html(report):
    html = f"""
    <html>
    <head>
        <meta charset="utf-8">
        <style>
            body {{
                font-family: Arial;
                background: #f5f7fa;
                margin: 40px;
            }}
            .slide {{
                background: white;
                padding: 30px;
                margin-bottom: 20px;
                border-radius: 10px;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            }}
        </style>
    </head>
    <body>

        <div class="slide">
            <h1>📊 AI規制レポート</h1>
            <pre>{report}</pre>
        </div>

    </body>
    </html>
    """

    with open("report.html", "w", encoding="utf-8") as f:
        f.write(html)

# =========================
# メイン
# =========================
def main():
    articles = collect_articles()
    results = []

    for art in articles:
        print("\n====================")
        print("処理:", art["source"], art["title"])

        text = fetch_content(art["url"])
        if not text:
            continue

        analysis = analyze(text)
        print("\n分析:", analysis)

        validation = validate(text, analysis)
        print("\n検証:", validation)

        if "NG" in validation:
            print("→ スキップ")
            continue

    results.append({
       "source": art["source"],
       "title": art["title"],
       "url": art["url"],   # ←これ追加
       "analysis": analysis
    })

    report = design_report(results)

    print("\n\n====================")
    print(report)

    save_html(report)

# 実行
if __name__ == "__main__":
    main()