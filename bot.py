import asyncio
import json
import logging
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from telegram.ext import Application, CommandHandler, ContextTypes

# --- 🔽 로깅 설정 🔽 ---
logger = logging.getLogger()
logger.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
file_handler = logging.FileHandler('bot.log', encoding='utf-8')
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)
stream_handler = logging.StreamHandler()
stream_handler.setFormatter(formatter)
logger.addHandler(stream_handler)
# -------------------------

# --- ‼️ 설정 정보 ‼️ ---
MY_TOKEN = '8495550180:AAE3-Y60zQ5QLHTubjEDsbyoAgqjFzI_rwA'
ADMIN_CHAT_ID = '6771807669'

BOARDS = {
    '공지사항': {
        'url': 'https://www.kunsan.ac.kr/board/list.kunsan?boardId=BBS_0000008&menuCd=DOM_000000105001001000&contentsSid=211&cpath=',
        'selector': '#content > div.bbs_list01 > table > tbody > tr:nth-child(1) > td.tit > a'
    },
    '학사/장학': {
        'url': 'https://www.kunsan.ac.kr/board/list.kunsan?boardId=BBS_0000009&menuCd=DOM_000000105001002000&contentsSid=212&cpath=',
        'selector': '#content > div.bbs_list01 > table > tbody > tr:nth-child(1) > td.tit > a'
    },
    '채용/모집/공고': {
        'url': 'https://www.kunsan.ac.kr/board/list.kunsan?boardId=BBS_0000010&menuCd=DOM_000000105001003000&contentsSid=213&cpath=',
        'selector': '#content > div.bbs_list01 > table > tbody > tr:nth-child(1) > td.tit > a'
    },
}

SUBSCRIPTION_FILE = 'subscriptions.json'
LAST_POSTS_FILE = 'last_posts.json'
KEYWORD_FILE = 'keywords.json'
# -------------------------

# --- 파일 관리 함수들 ---
def load_json(filename):
    try:
        with open(filename, 'r', encoding='utf-8') as f: return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError): return {}

def save_json(filename, data):
    with open(filename, 'w', encoding='utf-8') as f: json.dump(data, f, ensure_ascii=False, indent=4)

# --- 웹 크롤링 함수 ---
def get_latest_notice(url, selector):
    try:
        res = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
        soup = BeautifulSoup(res.text, "lxml")
        post = soup.select_one(selector)
        if not post: return None, None
        title = post.get_text(strip=True)
        link = urljoin(url, post['href'])
        return title, link
    except Exception as e:
        logger.error(f"크롤링 오류 ({url}): {e}")
        return None, None

# --- 텔레그램 명령어 처리 함수들 ---
async def start(update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("안녕하세요! 국립군산대학교 공지사항 알림 봇입니다.\n/help 명령어로 사용법을 확인하세요.")

async def list_boards(update, context: ContextTypes.DEFAULT_TYPE):
    board_names = list(BOARDS.keys())
    message = "구독 가능한 게시판 목록:\n- " + "\n- ".join(board_names)
    message += "\n\n예: /subscribe 학사장학"
    await update.message.reply_text(message)

async def subscribe(update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.message.chat_id)
    if not context.args or context.args[0] not in BOARDS:
        await update.message.reply_text("구독할 게시판 이름을 정확히 입력해주세요.\n(예: /subscribe 학사장학)")
        return

    board_name = context.args[0]
    db = load_json(SUBSCRIPTION_FILE)
    user_subs = db.get(chat_id, [])

    if board_name not in user_subs:
        user_subs.append(board_name)
        db[chat_id] = user_subs
        save_json(SUBSCRIPTION_FILE, db)
        await update.message.reply_text(f"✅ '{board_name}' 게시판을 구독 시작합니다.")
    else:
        await update.message.reply_text(f"이미 구독 중인 게시판입니다: '{board_name}'")

async def unsubscribe(update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.message.chat_id)
    if not context.args or context.args[0] not in BOARDS:
        await update.message.reply_text("구독 취소할 게시판 이름을 정확히 입력해주세요.")
        return

    board_name = context.args[0]
    db = load_json(SUBSCRIPTION_FILE)
    user_subs = db.get(chat_id, [])

    if board_name in user_subs:
        user_subs.remove(board_name)
        db[chat_id] = user_subs
        save_json(SUBSCRIPTION_FILE, db)
        await update.message.reply_text(f"🗑️ '{board_name}' 게시판 구독을 취소했습니다.")
    else:
        await update.message.reply_text(f"구독 중이지 않은 게시판입니다: '{board_name}'")


async def my_subscriptions(update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.message.chat_id)
    db = load_json(SUBSCRIPTION_FILE)
    user_subs = db.get(chat_id, [])

    if user_subs:
        await update.message.reply_text("현재 구독 중인 게시판:\n- " + "\n- ".join(user_subs))
    else:
        await update.message.reply_text("구독 중인 게시판이 없습니다.")

# (기존 subscribe, unsubscribe 함수 아래쪽에 추가)

async def add_keyword(update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.message.chat_id)
    if not context.args:
        await update.message.reply_text("추가할 키워드를 함께 입력해주세요. 예: /addkeyword 장학금")
        return
    
    keyword = context.args[0]
    db = load_json(KEYWORD_FILE)
    user_keywords = db.get(chat_id, [])
    
    if keyword not in user_keywords:
        user_keywords.append(keyword)
        db[chat_id] = user_keywords
        save_json(KEYWORD_FILE, db)
        await update.message.reply_text(f"✅ 키워드 '{keyword}'가 추가되었습니다.")
    else:
        await update.message.reply_text(f"이미 등록된 키워드입니다: '{keyword}'")

async def remove_keyword(update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.message.chat_id)
    if not context.args:
        await update.message.reply_text("삭제할 키워드를 함께 입력해주세요. 예: /removekeyword 장학금")
        return

    keyword = context.args[0]
    db = load_json(KEYWORD_FILE)
    user_keywords = db.get(chat_id, [])

    if keyword in user_keywords:
        user_keywords.remove(keyword)
        db[chat_id] = user_keywords
        save_json(KEYWORD_FILE, db)
        await update.message.reply_text(f"🗑️ 키워드 '{keyword}'가 삭제되었습니다.")
    else:
        await update.message.reply_text(f"등록되지 않은 키워드입니다: '{keyword}'")

async def my_keywords(update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.message.chat_id)
    db = load_json(KEYWORD_FILE)
    user_keywords = db.get(chat_id, [])

    if user_keywords:
        await update.message.reply_text("현재 등록된 키워드:\n- " + "\n- ".join(user_keywords))
    else:
        await update.message.reply_text("등록된 키워드가 없습니다.")

# (start 함수 아래쪽에 추가)

async def help_command(update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "--- 게시판 구독 ---\n"
        "/listboards - 구독 가능 게시판 보기\n"
        "/subscribe [게시판] - 구독\n"
        "/unsubscribe [게시판] - 구독 취소\n"
        "/mysubscriptions - 내 구독 목록\n\n"
        "--- 키워드 설정 ---\n"
        "/addkeyword [키워드] - 키워드 추가\n"
        "/removekeyword [키워드] - 키워드 삭제\n"
        "/mykeywords - 내 키워드 목록"
    )

# --- 백그라운드 자동 알림 함수 ---
async def auto_check_notices(context: ContextTypes.DEFAULT_TYPE):
    bot = context.bot
    last_posts = load_json(LAST_POSTS_FILE)
    subscriptions = load_json(SUBSCRIPTION_FILE)
    keywords_db = load_json(KEYWORD_FILE) # ◀️ 키워드 파일 불러오기

    for board_name, board_info in BOARDS.items():
        url, selector = board_info['url'], board_info['selector']
        new_title, new_link = get_latest_notice(url, selector)
        if not new_title: continue

        old_title, _ = last_posts.get(board_name, (None, None))

        if new_title != old_title:
            logger.info(f"[{board_name}] 새 공지 발견! -> {new_title}")
            last_posts[board_name] = (new_title, new_link)
            
            message = f"🔔 [{board_name}] 새 글!\n\n<a href='{new_link}'>{new_title}</a>"

            # 이 게시판을 구독한 모든 사용자를 확인
            for chat_id, user_subs in subscriptions.items():
                if board_name in user_subs:
                    
                    # 🔽 --- 키워드 필터링 로직 --- 🔽
                    user_keywords = keywords_db.get(chat_id, [])
                    
                    # 조건: 키워드를 아예 등록 안했거나, 제목에 키워드가 포함되거나
                    if not user_keywords or any(k in new_title for k in user_keywords):
                        try:
                            await bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
                        except Exception as e:
                            logger.error(f"{chat_id} 전송 실패: {e}")
                    # 🔼 --- 여기까지 --- 🔼
    
    save_json(LAST_POSTS_FILE, last_posts)

# --- 봇 시작 및 스케줄링 ---
async def post_init(application: Application):
    application.job_queue.run_repeating(auto_check_notices, interval=600, first=10)
    await application.bot.send_message(chat_id=ADMIN_CHAT_ID, text="✅ 다중 게시판 봇이 성공적으로 시작되었습니다.")
    logger.info("다중 게시판 봇이 성공적으로 시작되었습니다.")

def main():
    logger.info("알림봇을 시작합니다...")
    application = Application.builder().token(MY_TOKEN).build()
    
    # 명령어 핸들러 등록
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("listboards", list_boards))
    application.add_handler(CommandHandler("subscribe", subscribe))
    application.add_handler(CommandHandler("unsubscribe", unsubscribe))
    application.add_handler(CommandHandler("mysubscriptions", my_subscriptions))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("addkeyword", add_keyword))
    application.add_handler(CommandHandler("removekeyword", remove_keyword))
    application.add_handler(CommandHandler("mykeywords", my_keywords))
    
    application.post_init = post_init
    application.run_polling()

if __name__ == "__main__":
    main()