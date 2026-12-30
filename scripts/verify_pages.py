#!/usr/bin/env python3
"""核对成品页面的链接、正文、结构化数据与发布目录"""

import csv
import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
BASE = 'https://geshui.moujc.cn'
PROMO_PAGES = {'index.html', 'promo-detail.html', 'install_guide.html', 'pay.html', 'customer-cases.html', 'product-tax.html', 'product-leave.html', 'product-social-insurance.html', 'service-image-editing.html'}
NOINDEX_PAGES = {'pay.html', 'promo-detail.html'}
ENGLISH_PAGE = 'en/personal-income-tax-simulator.html'
CHINESE_PROJECT_PAGE = 'personal-income-tax-simulator.html'


class Node:
    def __init__(self, tag='', attrs=()):
        self.tag = tag
        self.attrs = dict(attrs)
        self.children = []

    def text(self):
        return ''.join(child.text() if isinstance(child, Node) else child for child in self.children)

    def find(self, tag=None, **attrs):
        found = []
        if (tag is None or self.tag == tag) and all(self.attrs.get(key) == value for key, value in attrs.items()):
            found.append(self)
        for child in self.children:
            if isinstance(child, Node):
                found.extend(child.find(tag, **attrs))
        return found


class Parser(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack = [self.root]
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in ('area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'):
            self.stack.append(node)

    def handle_endtag(self, tag):
        for pos in range(len(self.stack) - 1, 0, -1):
            if self.stack[pos].tag == tag:
                self.stack = self.stack[:pos]
                break

    def handle_data(self, text):
        self.stack[-1].children.append(text)


def site_path(file):
    path = '/' + str(file.relative_to(DOCS))
    return path[:-10] if path.endswith('index.html') else path


def resolve(url):
    parsed = urlsplit(url)
    target = DOCS / unquote(parsed.path).lstrip('/')
    return target / 'index.html' if target.is_dir() else target


def visible_faq(container):
    """读取问答区域内相邻的问题标题与回答正文"""
    pairs = []
    question = None
    for child in container.children:
        if not isinstance(child, Node):
            continue
        if child.tag == 'h3':
            assert question is None, 'FAQ question without an answer'
            question = child.text()
        elif child.tag == 'p' and question is not None:
            pairs.append((question, child.text()))
            question = None
    assert question is None, 'FAQ question without an answer'
    return pairs


def verify_homepage_markup(homepage, detail, content):
    """核对首页问答、产品目录和详情页中的同一款软件"""
    assert homepage.find('link', rel='describedby', href='/llms.txt'), 'Missing homepage llms.txt link'
    robots = homepage.find('meta', name='robots')
    assert len(robots) == 1 and set(robots[0].attrs['content'].split(',')) == {
        'index', 'follow', 'max-image-preview:large', 'max-snippet:-1'
    }, 'Incorrect homepage preview settings'

    # 比较首屏源码中的折叠问答，排除第一项注意事项
    scripts = homepage.find('script', type='application/ld+json')
    assert len(scripts) == 1
    graph = json.loads(scripts[0].text())['@graph']
    page, = [node for node in graph if node['@type'] == 'CollectionPage']
    faq, = [node for node in graph if node['@type'] == 'FAQPage']
    assert faq['@id'] == faq['url'] == page['hasPart']['@id'] == BASE + '/#faq'
    assert faq['isPartOf']['@id'] == page['@id']
    rows = homepage.find(id='faq')[0].find('details')
    visible = [(row.find('summary')[0].text(), row.find('p')[0].text()) for row in rows]
    assert [title for title, _ in visible] == [entry['question'] for entry in content['faqs']]
    assert visible[0] == ('注意事项', ''.join(content['faqs'][0]['points']))
    assert len(visible) > 1 and visible[1:] == [
        (entry['name'], entry['acceptedAnswer']['text']) for entry in faq['mainEntity']
    ], 'Homepage FAQ differs from visible answers'

    # 详情与首页必须指向相同的产品、平台和价格
    app, = [node for node in graph if node['@type'] == 'SoftwareApplication']
    detail_graph = json.loads(detail.find('script', type='application/ld+json')[0].text())['@graph']
    assert [item for item in detail_graph if item['@type'] == 'SoftwareApplication'] == [app]
    assert app['@id'] == BASE + '/product-tax.html#product' and app['name'] == '个税模拟器'
    assert {'个人税费模拟器', '个人所得税模拟器', '个税 App 模拟器'} <= set(app['alternateName'])
    assert app['operatingSystem'] == ['Android', 'iOS'] and app['applicationCategory'] == 'EducationalApplication'
    assert app['offers']['price'] == next(p['price_cny'] for p in content['products'] if p['id'] == 'tax')
    entry, = [item for item in page['mainEntity']['itemListElement'] if item['url'] == app['url']]
    assert entry['item']['@id'] == app['@id']
    return len(faq['mainEntity'])


def main():
    pages = json.loads((ROOT / 'content/pages.json').read_text())
    files = sorted(DOCS.rglob('*.html'))
    trees = {file: Parser(file.read_text()).root for file in files}
    expected_urls = {BASE + site_path(file) for file in files}
    titles = []
    links = 0
    table_rows = 0
    navigation = {}
    for file, tree in trees.items():
        prefix = str(file.relative_to(ROOT))
        relative_path = str(file.relative_to(DOCS))
        title = tree.find('title')
        assert len(title) == 1 and title[0].text().strip(), prefix + ': title'
        descriptions = tree.find('meta', name='description')
        assert len(descriptions) == 1 and descriptions[0].attrs.get('content', '').strip(), prefix + ': description'
        if relative_path in NOINDEX_PAGES:
            assert title[0].text() == '灵活就业指导', prefix + ': site brand'
        else:
            titles.append(title[0].text())
            if relative_path in PROMO_PAGES:
                assert title[0].text().strip() != '灵活就业指导', prefix + ': missing page topic'
                assert tree.find('meta', property='og:title', content=title[0].text()), prefix + ': og:title'
                description = descriptions[0].attrs['content']
                assert tree.find('meta', property='og:description', content=description), prefix + ': og:description'
                assert tree.find('meta', property='og:url', content=BASE + site_path(file)), prefix + ': og:url'
        assert len(tree.find('h1')) == 1, prefix + ': h1'
        if file != DOCS / 'index.html':
            back_links = [node for node in tree.find('a') if 'data-page-back' in node.attrs]
            assert len(back_links) == 1 and back_links[0].attrs.get('href'), prefix + ': secondary page return link'
            assert any(node.attrs.get('href', '').endswith('assets/page-navigation.css') for node in tree.find('link', rel='stylesheet')), prefix + ': shared return styles'
        if relative_path not in PROMO_PAGES and relative_path != ENGLISH_PAGE:
            fields = tree.find('div', **{'class': 'table-scroll field-table'})
            assert len(fields) == 1, prefix + ': field reference table'
            region = fields[0]
            assert region.attrs.get('role') == 'region' and region.attrs.get('tabindex') == '0', prefix + ': keyboard table access'
            assert region.find(id=region.attrs.get('aria-labelledby', '')), prefix + ': accessible table label'
            table = region.find('table')[0]
            assert table.find('caption')[0].text().strip(), prefix + ': table caption'
            assert [cell.text() for cell in table.find('th', scope='col')] == ['字段', '含义', '常见误解'], prefix + ': field table columns'
            rows = table.find('tbody')[0].find('tr')
            assert len(rows) >= 4, prefix + ': too few field explanations'
            for row in rows:
                assert len(row.find('th', scope='row')) == 1 and len(row.find('td')) == 2, prefix + ': field table cell structure'
                assert all(cell.text().strip() for cell in row.children if isinstance(cell, Node)), prefix + ': empty field cell'
            table_rows += len(rows)
            contact = tree.find('aside', **{'class': 'qq-bar'})
            assert len(contact) == 1 and 'QQ：2430239942' in contact[0].text(), prefix + ': prominent QQ contact'
            assert len([node for node in contact[0].find('button') if 'data-copy-qq' in node.attrs]) == 1, prefix + ': QQ copy button'
            assert tree.find('link', href='/assets/contact.css'), prefix + ': contact styles'
            assert tree.find('script', src='/assets/contact.js'), prefix + ': contact interaction'
            footer = tree.find('footer')
            assert len(footer) == 1 and '个税模拟器（Geshui Simulator）是 Mou652 维护的非官方个税界面教学演示工具' in footer[0].text(), prefix + ': shared project footer'
        canonical = tree.find('link', rel='canonical')
        assert len(canonical) == 1 and canonical[0].attrs['href'] == BASE + site_path(file), prefix + ': canonical'
        noindex = any('noindex' in node.attrs.get('content', '').lower() for node in tree.find('meta', name='robots'))
        assert noindex == (relative_path in NOINDEX_PAGES), prefix + ': indexing policy'
        for node in tree.find():
            for attr in ['href', 'src']:
                if not node.attrs.get(attr):
                    continue
                url = urljoin(BASE + site_path(file), node.attrs[attr])
                parsed = urlsplit(url)
                if parsed.netloc != 'geshui.moujc.cn':
                    continue
                if parsed.path in ('/leave-certificate/', '/leave-certificate/editor.html'):
                    continue  # 动态工具由官网服务器提供，另行验证线上接口
                target = resolve(url)
                assert target.is_file(), f'{prefix}: missing {url}'
                if parsed.fragment and target.suffix == '.html':
                    assert trees[target].find(id=unquote(parsed.fragment)), f'{prefix}: missing anchor {url}'
                links += 1
        for script in tree.find('script', type='application/ld+json'):
            structured_data = script.text()
            json.loads(structured_data)
            assert BASE + '/#app' not in structured_data, prefix + ': legacy tax app reference'
        address = BASE + site_path(file)
        destinations = set()
        for anchor in tree.find('a'):
            url = urlsplit(urljoin(address, anchor.attrs.get('href', '')))
            if anchor.text().strip() in ('使用教程', '全部个税演示教程'):
                assert url.geturl() == BASE + '/guides/', prefix + ': wrong tutorial directory'
            if url.path.endswith('/index.html'):
                url = url._replace(path=url.path[:-10])
            destination = url._replace(fragment='', query='').geturl()
            if destination in expected_urls and destination != address:
                destinations.add(destination)
        minimum_links = 1 if str(file.relative_to(DOCS)) in PROMO_PAGES else 3
        assert len(destinations) >= minimum_links, prefix + ': insufficient internal page links'
        navigation[address] = destinations
    assert len(titles) == len(set(titles)), 'Duplicate page titles'
    alternate_urls = {'en': BASE + '/' + ENGLISH_PAGE, 'zh-CN': BASE + '/' + CHINESE_PROJECT_PAGE}
    for language, url in alternate_urls.items():
        tree = trees[resolve(url)]
        assert tree.find('html', lang=language), url + ': document language'
        alternatives = {node.attrs['hreflang']: node.attrs['href'] for node in tree.find('link', rel='alternate') if 'hreflang' in node.attrs}
        assert alternatives == alternate_urls, url + ': language alternates'

    field_tables = json.loads((ROOT / 'content/field-tables.json').read_text(encoding='utf-8'))
    tutorial_urls = expected_urls - {BASE + '/' + path for path in PROMO_PAGES if path != 'index.html'}
    tutorial_urls.remove(BASE + '/' + ENGLISH_PAGE)
    assert {BASE + path for path in field_tables} == tutorial_urls, 'Field table coverage differs from tutorial pages'
    visited = set()
    pending = [BASE + '/']
    while pending:
        address = pending.pop()
        if address not in visited:
            visited.add(address)
            pending.extend(navigation[address] - visited)
    indexable_urls = expected_urls - {BASE + '/' + path for path in NOINDEX_PAGES}
    assert indexable_urls <= visited, ('Pages unreachable from homepage', indexable_urls - visited)
    faq_count = 0
    howto_count = 0
    for page in pages:
        file = DOCS / page['path'].lstrip('/')
        tree = trees[file]
        data = json.loads(tree.find('script', type='application/ld+json')[0].text())['@graph']
        faq = next(node for node in data if node['@type'] == 'FAQPage')
        visible = tree.find('div', **{'class': 'faq-item'})
        actual_faq = [(item.find('h3')[0].text(), item.find('p')[0].text()) for item in visible]
        structured_faq = [(item['name'], item['acceptedAnswer']['text']) for item in faq['mainEntity']]
        assert actual_faq == structured_faq, page['path'] + ': FAQ differs'
        faq_count += len(actual_faq)
        howto = [node for node in data if node['@type'] == 'HowTo']
        if howto:
            for pos, step in enumerate(howto[0]['step'], 1):
                visible_step = tree.find('li', id=f'step-{pos}')[0]
                assert visible_step.find('h3')[0].text() == step['name']
                assert visible_step.find('p')[0].text() == step['text']
                howto_count += 1
        assert not any(node.get('@type') in ('Organization', 'SearchAction') for node in data)
        assert file.with_suffix('.md').is_file()

    # 核对手工维护页面的问答与页面关联
    for path, tag, attrs in [
        ('guides/configure-demo-data.html', 'article', {}),
        ('guides/screenshot-and-recording.html', 'article', {}),
    ]:
        tree = trees[DOCS / path]
        data = json.loads(tree.find('script', type='application/ld+json')[0].text())['@graph']
        faq_nodes = [node for node in data if node['@type'] == 'FAQPage']
        assert len(faq_nodes) == 1, path + ': expected one FAQ entity'
        faq = faq_nodes[0]
        actual_faq = visible_faq(tree.find(tag, **attrs)[0])
        structured_faq = [(item['name'], item['acceptedAnswer']['text']) for item in faq['mainEntity']]
        assert actual_faq and actual_faq == structured_faq, path + ': FAQ differs'
        page = next(node for node in data if node['@type'] == 'WebPage')
        assert faq['isPartOf']['@id'] == page['@id'], path + ': FAQ page reference'
        assert page['hasPart']['@id'] == faq['@id'], path + ': page FAQ reference'
        assert trees[resolve(faq['url'])].find(id=urlsplit(faq['url']).fragment), path + ': missing FAQ anchor'
        faq_count += len(actual_faq)

    # 核对动态产品页使用的本地资料
    promo = json.loads((ROOT / 'content/promo-site.json').read_text(encoding='utf-8'))
    shipped = (DOCS / 'assets/promo/config.js').read_text(encoding='utf-8')
    assert json.loads(shipped.removeprefix('window.MOU_PROMO_CONFIG = ').rstrip(';\n')) == promo, 'Product config is out of sync'
    products = promo['promo_content']['products']
    assert [(item['id'], item['price_cny']) for item in products] == [
        ('tax', 179), ('image-editing', None), ('social-insurance', 120), ('leave', 50), ('grand-slam', 288),
    ], 'Product order or prices differ'
    homepage = trees[DOCS / 'index.html']
    faq_count += verify_homepage_markup(homepage, trees[DOCS / 'product-tax.html'], promo['promo_content'])
    first_use = trees[DOCS / 'guides/getting-started.html']
    first_links = {urljoin(BASE + '/guides/getting-started.html', node.attrs['href']) for node in first_use.find('a')}
    for path in ('/product-tax.html', '/install_guide.html#android', '/install_guide.html#iphone', '/#demo'):
        assert BASE + path in first_links, 'Missing first-use link: ' + path
    for name in ('360-site-verification', 'sogou_site_verification'):
        tags = homepage.find('meta', name=name)
        assert len(tags) == 1 and tags[0].attrs.get('content'), name + ': missing verification'
    assert homepage.find('h1')[0].text().strip() == promo['promo_content']['hero_title']
    assert homepage.find(id='leave-certificate'), 'Missing leave certificate entry'
    assert len(homepage.find('video')) == 2, 'Missing device recordings'
    product_links = homepage.find(id='productGrid')[0].find('a')
    assert [link.attrs['href'] for link in product_links[:4]] == [product['seo_path'] for product in products if product['kind'] != 'bundle'], 'Homepage product order differs'
    payment_fallback = trees[DOCS / 'pay.html'].find(id='paymentPageContent')[0].text()
    for product in products:
        if product['price_cny'] is None:
            assert product['title'] not in payment_fallback, product['id'] + ': listed for payment'
        else:
            assert f"{product['title']} {product['price_cny']}元" in payment_fallback, product['id']
        if product['kind'] != 'bundle':
            detail = trees[DOCS / product['seo_path']]
            assert detail.find('title')[0].text() == product['seo_title'], product['id'] + ': runtime title differs'
            if product['price_cny'] is None:
                entity = json.loads(detail.find('script', type='application/ld+json')[0].text())['@graph'][0]
                assert 'offers' not in entity and not detail.find(id='detailPrice')[0].text(), product['id'] + ': displays a price'
    assert promo['promo_content']['faqs'][0]['question'] == '注意事项', 'Usage notice must be the first FAQ'
    assert all((DOCS / urlsplit(item['image_url']).path).is_file() for item in products if item['kind'] != 'bundle'), 'Product preview is missing'
    assert len(trees[DOCS / 'customer-cases.html'].find('article', **{'class': 'case-card'})) == 9, 'Customer cases are incomplete'
    for asset in DOCS.rglob('*'):
        if asset.suffix in ('.html', '.js', '.json', '.md', '.txt'):
            source = asset.read_text(encoding='utf-8')
            assert not re.search(r'https?://[^\s<>\"\']*(?:geshui-apk|\.apk(?:[?/#]|$))', source), 'Public package URL: ' + str(asset)

    # 核对目录页的可见导航与面包屑
    directory = trees[DOCS / 'guides/index.html']
    data = json.loads(directory.find('script', type='application/ld+json')[0].text())['@graph']
    collection = next(node for node in data if node['@type'] == 'CollectionPage')
    breadcrumb = next(node for node in data if node['@type'] == 'BreadcrumbList')
    assert collection['breadcrumb']['@id'] == breadcrumb['@id'], 'Directory breadcrumb reference'
    trail = breadcrumb['itemListElement']
    assert [item['position'] for item in trail] == [1, 2], 'Directory breadcrumb positions'
    assert [item['item'] for item in trail] == [BASE + '/', BASE + '/guides/'], 'Directory breadcrumb URLs'
    visible_trail = directory.find('p', **{'class': 'breadcrumb'})[0]
    assert visible_trail.text() == ' / '.join(item['name'] for item in trail), 'Directory breadcrumb differs'
    assert urljoin(BASE + '/guides/', visible_trail.find('a')[0].attrs['href']) == trail[0]['item']

    with (ROOT / 'content/page-matrix.csv').open() as handle:
        matrix = list(csv.DictReader(handle))
    assert len(matrix) == 50 and len({row['URL路径'] for row in matrix}) == 50
    assert all(resolve(BASE + row['URL路径']).is_file() for row in matrix)
    sitemap = ET.parse(DOCS / 'sitemap.xml')
    urls = [node.text for node in sitemap.findall('.//{*}loc')]
    assert len(urls) == len(set(urls))
    assert urls == (DOCS / 'sitemap.txt').read_text(encoding='utf-8').splitlines(), 'Text sitemap differs'
    routed_urls = {BASE + '/leave-certificate/'}
    assert set(urls) == indexable_urls | routed_urls, ('Sitemap mismatch', (indexable_urls | routed_urls).symmetric_difference(urls))
    for url in re.findall(r'\]\((https://geshui\.moujc\.cn/[^)]*)\)', (DOCS / 'llms.txt').read_text()):
        if url in routed_urls:
            continue
        assert resolve(url).is_file(), 'llms: ' + url
    robots = RobotFileParser()
    rules = (DOCS / 'robots.txt').read_text(encoding='utf-8')
    robots.parse(rules.splitlines())
    frequent_pages = re.findall(r'^Indexpage: (\S+?)\$?$', rules, re.M)
    assert frequent_pages and set(frequent_pages) <= set(urls), 'Invalid 360 Indexpage URLs'
    # 检查两家搜索引擎能否读取地图及其中的每个网址
    search_agents = ['360Spider', 'Sogou web spider/4.0', 'Sogou inst spider/4.0']
    for agent in search_agents:
        for url in [BASE + '/sitemap.xml', BASE + '/sitemap.txt', *urls]:
            assert robots.can_fetch(agent, url), (agent, url)
    agents = ['Bytespider','Baiduspider','GPTBot','OAI-SearchBot','ChatGPT-User','ClaudeBot','Claude-SearchBot','Claude-User','PerplexityBot','Perplexity-User','Googlebot','bingbot']
    agents.extend(search_agents)
    for agent in agents:
        for path in ['/', '/llms.txt', '/guides/income-detail-lookup.html', '/guides/income-detail-lookup.md']:
            assert robots.can_fetch(agent, BASE + path), (agent, path)
    print(json.dumps({'html_pages':len(files),'field_tables':len(field_tables),'field_explanations':table_rows,'prominent_qq_contacts':len(tutorial_urls),'qq_copy_buttons':len(tutorial_urls),'reachable_from_home':len(visited),'shared_project_footers':len(tutorial_urls),'matrix_entries':len(matrix),'new_articles':len(pages),'local_links':links,'matching_faq_answers':faq_count,'matching_howto_steps':howto_count,'sitemap_urls':len(urls),'crawler_agents_verified':len(agents),'result':'passed'},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
