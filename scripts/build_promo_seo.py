#!/usr/bin/env python3
"""从现有产品资料生成可直接抓取的详情页并同步站点地图"""

import argparse
import json
import re
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
BASE = 'https://geshui.moujc.cn/'


def article_html(node):
    """将产品文档转换为首屏可读取的介绍与图片"""
    kind = node.get('type')
    attrs = node.get('attrs', {})
    if kind == 'text':
        label = escape(node.get('text', ''))
        for mark in node.get('marks', []):
            if mark.get('type') != 'link':
                continue
            href = mark.get('attrs', {}).get('href', '')
            if re.fullmatch(r'/(?:[a-z0-9_-]+/)*[a-z0-9_-]+\.html', href) and (DOCS / href[1:]).is_file():
                return f'<a href="{escape(href, quote=True)}">{label}</a>'
        return label
    children = ''.join(article_html(child) for child in node.get('content', []))
    if kind == 'heading':
        level = min(3, max(2, int(attrs.get('level', 2))))
        return f'<h{level}>{children}</h{level}>'
    if kind == 'paragraph':
        return '<p>' + children + '</p>'
    if kind == 'image':
        return ('<figure><img loading="lazy" src="' + escape(attrs['src'], quote=True)
                + '" alt="' + escape(attrs.get('alt', ''), quote=True) + '"><figcaption>'
                + escape(attrs.get('caption', '')) + '</figcaption></figure>')
    return children


def set_text(source, element_id, text):
    """替换详情模板中指定业务字段的初始正文"""
    pattern = r'(<[a-z0-9]+\b[^>]*\bid="' + element_id + r'"[^>]*>).*?(</[a-z0-9]+>)'
    result, count = re.subn(pattern, lambda match: match[1] + escape(text) + match[2], source, count=1, flags=re.S)
    if count != 1:
        raise ValueError('详情模板缺少字段：' + element_id)
    return result


def homepage_faq(content):
    """从同一份问答生成可展开的正文和搜索标记"""
    icon = ('<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            '<path d="M4 12h16M12 4v16"/></svg>')
    rows = []
    questions = []
    for entry in content['faqs']:
        title = entry['question']
        if 'points' in entry:
            # 注意事项保留在问答区首位，不作为问题提交
            body = '<br>'.join(escape(point) for point in entry['points'])
        else:
            answer = entry['answer']
            if entry.get('include_prices'):
                prices = []
                for product in content['products']:
                    if not product.get('enabled', True) or product['price_cny'] is None:
                        continue
                    name = product['title'] + ('套餐' if product['kind'] == 'bundle' else '')
                    prices.append(f"{name} {product['price_cny']} 元")
                answer = '，'.join(prices) + '。' + answer
            body = escape(answer)
            questions.append({'@type': 'Question', 'name': title,
                              'acceptedAnswer': {'@type': 'Answer', 'text': answer}})
        rows.append(f'        <details><summary>{escape(title)}{icon}</summary><p>{body}</p></details>')
    return '\n'.join(rows), questions


def sync_homepage(content, application):
    """同步首页问答和个税软件实体，保留原有品牌及产品目录"""
    target = DOCS / 'index.html'
    original = target.read_text(encoding='utf-8')
    rows, questions = homepage_faq(content)
    source, count = re.subn(r'(<div class="qa" id="faqList">).*?</div>',
                            lambda m: m[1] + '\n' + rows + '\n      </div>', original, flags=re.S)
    if count != 1:
        raise ValueError('首页应有一个常见问题列表')

    # 目录项与产品详情共用同一软件标识
    script = re.search(r'<script type="application/ld\+json">(.*?)</script>', source, re.S)
    data = json.loads(script[1])
    graph = data['@graph']
    page = next(item for item in graph if item['@type'] == 'CollectionPage')
    entries = page['mainEntity']['itemListElement']
    tax = next(item for item in entries if item['url'] == application['url'])
    tax['item'] = {'@id': application['@id']}
    faq = {'@type': 'FAQPage', '@id': BASE + '#faq', 'url': BASE + '#faq',
           'isPartOf': {'@id': page['@id']}, 'mainEntity': questions}
    page['hasPart'] = {'@id': faq['@id']}
    graph[:] = [item for item in graph if item.get('@id') not in (application['@id'], faq['@id'])]
    graph.extend([application, faq])
    markup = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    source = source[:script.start(1)] + markup + source[script.end(1):]
    if source == original:
        return False
    target.write_text(source, encoding='utf-8')
    return True


def main():
    """生成产品规范页面并保留未修改教程的更新时间"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--changed', action='append', default=[], help='本次实际修改的其他页面路径')
    args = parser.parse_args()
    updated = {BASE + path.lstrip('/') for path in args.changed}
    config = json.loads((ROOT / 'content/promo-site.json').read_text(encoding='utf-8'))
    products = [product for product in config['promo_content']['products'] if product['kind'] != 'bundle']
    template = (DOCS / 'promo-detail.html').read_text(encoding='utf-8')
    video_template = re.search(r'  <template id="androidDemoTemplate">\n(.*?)  </template>\n', template, flags=re.S)
    if video_template is None:
        raise ValueError('详情模板缺少录屏演示')
    demo_video = ''.join('        ' + line for line in video_template[1].splitlines(keepends=True))
    template = template.replace(video_template[0], '')
    for product in products:
        canonical = BASE + product['seo_path']
        source = re.sub(r'<title>.*?</title>', '<title>' + escape(product['seo_title']) + '</title>', template)
        source = re.sub(r'<meta name="description"[^>]*>', '<meta name="description" content="' + escape(product['seo_description'], quote=True) + '">', source)
        source = re.sub(r'\s*<meta name="robots"[^>]*>', '', source)
        source = re.sub(r'<link rel="canonical"[^>]*>', '<link rel="canonical" href="' + canonical + '">', source)
        source = source.replace('<body class="detail-page">', '<body class="detail-page" data-product-id="' + product['id'] + '">')
        source = source.replace('id="detailContent" hidden', 'id="detailContent"').replace('id="detailState" class=', 'id="detailState" hidden class=')
        price = product['price_cny']
        price_text = ' · '.join(filter(None, [f'¥ {price} 元' if price is not None else '', product.get('license_label')]))
        if price is None:
            source = re.sub(r'<button\b[^>]*\bclass="button nav-purchase"[^>]*>.*?</button>', '', source)
        if not price_text:
            source = source.replace('id="detailPrice"', 'id="detailPrice" hidden')
        for field, value in [('detailTitle', product['seo_h1']), ('crumbProduct', product['title']), ('detailDescription', product['seo_description']), ('detailPrice', price_text), ('detailCategory', product['category'] + ' · ' + product['platform_label'])]:
            source = set_text(source, field, value)
        if product.get('usage_steps'):
            steps = ''.join(f'<div><b>{index:02}</b><strong>{escape(title)}</strong><p>{escape(description)}</p></div>'
                            for index, (title, description) in enumerate(product['usage_steps'], 1))
            source = re.sub(r'(<div class="detail-steps">).*?(</div></section>)', lambda match: match[1] + steps + match[2], source, flags=re.S)
        source = source.replace('<article id="detailArticle" class="rich-article"></article>', '<article id="detailArticle" class="rich-article">' + article_html(product['details_doc']) + '</article>')
        if product['id'] == 'tax':
            source = source.replace(
                '<div class="detail-visual" id="detailVisual" aria-label="产品界面示意"></div>',
                '<div class="detail-visual has-demo-video" id="detailVisual">\n' + demo_video + '          </div>',
            )
        else:
            source = source.replace('  <link rel="stylesheet" href="assets/promo/demo-videos.css">\n', '')
        source = source.replace('请开启 JavaScript 查看产品介绍，或', '产品介绍可直接阅读；开启 JavaScript 可使用图片预览及咨询按钮，也可')
        entity = {'@type': 'SoftwareApplication' if product['id'] == 'tax' else 'Service', '@id': canonical + '#product', 'name': product['seo_h1'], 'description': product['seo_description'], 'url': canonical, 'image': BASE + product['image_url']}
        if price is not None:
            entity['offers'] = {'@type': 'Offer', 'price': price, 'priceCurrency': 'CNY', 'url': canonical}
        if product['id'] == 'tax':
            entity.update(name='个税模拟器', operatingSystem=['Android', 'iOS'],
                          applicationCategory='EducationalApplication',
                          alternateName=['个人所得税模拟器', '个人税费模拟器', '个税 App 模拟器', 'Geshui Simulator'])
            if sync_homepage(config['promo_content'], entity):
                updated.add(BASE)
        page_name = product['seo_h1'] if product['id'] == 'tax' else product['seo_title']
        graph = {'@context': 'https://schema.org', '@graph': [entity, {'@type': 'WebPage', '@id': canonical + '#page', 'name': page_name, 'url': canonical, 'description': product['seo_description'], 'mainEntity': {'@id': entity['@id']}, 'isPartOf': {'@id': BASE + '#website'}}, {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': '灵活就业指导', 'item': BASE}, {'@type': 'ListItem', 'position': 2, 'name': product['seo_h1'], 'item': canonical}]}]}
        social = '<meta property="og:type" content="website"><meta property="og:title" content="' + escape(product['seo_title'], quote=True) + '"><meta property="og:description" content="' + escape(product['seo_description'], quote=True) + '"><meta property="og:url" content="' + canonical + '"><meta property="og:image" content="' + BASE + product['image_url'] + '">'
        source = source.replace('</head>', social + '\n<script type="application/ld+json">' + json.dumps(graph, ensure_ascii=False).replace('</', '<\\/') + '</script>\n</head>')
        target = DOCS / product['seo_path']
        if not target.exists() or target.read_text(encoding='utf-8') != source:
            target.write_text(source, encoding='utf-8')
            updated.add(canonical)

    # 保持运行时产品资料与静态正文一致
    (DOCS / 'assets/promo/config.js').write_text('window.MOU_PROMO_CONFIG = ' + json.dumps(config, ensure_ascii=False, indent=2) + ';\n', encoding='utf-8')
    namespace = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    ET.register_namespace('', namespace)
    sitemap = ET.parse(DOCS / 'sitemap.xml')
    root = sitemap.getroot()
    for entry in list(root):
        if entry.findtext('{*}loc') in {BASE + 'pay.html', BASE + 'promo-detail.html'}:
            root.remove(entry)
    known = {entry.findtext('{*}loc'): entry for entry in root}
    for url in sorted(updated):
        entry = known.get(url)
        if entry is None:
            entry = ET.SubElement(root, '{' + namespace + '}url')
            ET.SubElement(entry, '{' + namespace + '}loc').text = url
        modified = entry.find('{*}lastmod')
        if modified is None:
            modified = ET.SubElement(entry, '{' + namespace + '}lastmod')
        modified.text = datetime.now(ZoneInfo('Asia/Shanghai')).date().isoformat()
    ET.indent(sitemap, space='  ')
    sitemap.write(DOCS / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    print(f'已生成 {len(products)} 个静态产品详情页并同步站点地图')


if __name__ == '__main__':
    main()
