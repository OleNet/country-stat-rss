import requests
from bs4 import BeautifulSoup
import hashlib
import time
import smtplib
from email.mime.text import MIMEText
import os
import json

# 配置信息
URL = 'https://www.stats.gov.cn/sj/zxfb/'
CONFIG_FILE = 'config.json'
CACHE_FILE = 'last_content.md5'
CONTENT_FILE = 'last_content.html'  # 新增：保存完整内容的文件
CHECK_INTERVAL = 300  # 检查间隔（秒）

def load_config():
    if not os.path.exists(CONFIG_FILE):
        config = {
            'smtp_server': 'smtp.qq.com',
            'smtp_port': 465,
            'smtp_username': '17789917@qq.com',
            'smtp_password': 'hplxtkgipgjebjha',
            'recipient_email': '17789917@qq.com'
        }
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4)
        print(f'请先配置 {CONFIG_FILE} 文件中的邮箱信息')
        exit(1)

    with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_page_content():
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    response = requests.get(URL, headers=headers)
    response.encoding = 'utf-8'
    return response.text

def get_data_block(html):
    soup = BeautifulSoup(html, 'html.parser')
    # 找到数据发布区块
    data_block = soup.find('div', class_='list-content')
    if data_block:
        # 提取所有文章标题和链接
        articles = []
        for item in data_block.find_all('a'):
            title = item.get_text(strip=True)
            link = item.get('href', '')
            if title and link:
                articles.append({'title': title, 'link': link})
        return articles
    return []

def calculate_md5(content):
    return hashlib.md5(str(content).encode('utf-8')).hexdigest()

def format_articles(articles):
    # return '\n'.join([f"- {article['title']}\n  链接：{article['link']}" for article in articles])
    return '\n'.join([f"- {article['title']}" for article in articles])

def find_differences(old_articles, new_articles):
    old_titles = {article['title'] for article in old_articles}
    new_titles = {article['title'] for article in new_articles}

    added = new_titles - old_titles
    removed = old_titles - new_titles

    added_articles = [article for article in new_articles if article['title'] in added]
    removed_articles = [article for article in old_articles if article['title'] in removed]

    return added_articles, removed_articles

def send_email(config, old_articles, new_articles):
    added_articles, removed_articles = find_differences(old_articles, new_articles)

    message = '国家统计局数据发布页面更新通知\n\n'

    if added_articles:
        message += '新增内容：\n'
        message += format_articles(added_articles)
        message += '\n\n'

    if removed_articles:
        message += '移除内容：\n'
        message += format_articles(removed_articles)
        message += '\n\n'

    message += f'\n完整内容请访问：{URL}'

    msg = MIMEText(message)
    msg['Subject'] = '国家统计局数据发布更新通知'
    msg['From'] = config['smtp_username']
    msg['To'] = config['recipient_email']

    try:
        with smtplib.SMTP_SSL(config['smtp_server'], config['smtp_port']) as server:
            server.login(config['smtp_username'], config['smtp_password'])
            server.send_message(msg)
            try:
                server.quit()
            except Exception:
                pass
        print('更新通知邮件已发送')
        return True
    except Exception as e:
        print(f'发送邮件失败: {str(e)}')
        return False

def save_content(articles):
    # 保存MD5
    with open(CACHE_FILE, 'w') as f:
        f.write(calculate_md5(str(articles)))

    # 保存完整内容
    with open(CONTENT_FILE, 'w', encoding='utf-8') as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)

def load_last_content():
    try:
        with open(CONTENT_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return []

def main():
    config = load_config()

    # 如果缓存文件不存在，创建初始缓存
    if not os.path.exists(CACHE_FILE):
        content = get_page_content()
        articles = get_data_block(content)
        save_content(articles)
        print('初始化缓存完成')
        return

    while True:
        try:
            # 读取上次的内容
            last_articles = load_last_content()
            last_md5 = calculate_md5(str(last_articles))

            # 获取当前内容
            content = get_page_content()
            current_articles = get_data_block(content)
            current_md5 = calculate_md5(str(current_articles))

            # 比较内容是否变化
            if current_md5 != last_md5:
                print('检测到页面更新')
                send_email(config, last_articles, current_articles)
                save_content(current_articles)
            else:
                print('暂无更新')

        except Exception as e:
            print(f'监控过程出现错误: {str(e)}')

        time.sleep(CHECK_INTERVAL)

if __name__ == '__main__':
    print("start")
    main()
