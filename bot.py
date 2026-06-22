# =============================================
# 기본 봇 구조 및 단어 필터링 방식 참고:
# owengaspard/discord.py-blocked-words-bot
# https://github.com/owengaspard/discord.py-blocked-words-bot
# (MIT License)
#
# 위 코드에서 참고한 부분:
# - blockedWords 리스트를 이용한 단어 감지 구조
# - on_message 이벤트에서 메시지 내용을 순회하며 금지어 확인하는 방식
#
# 본인이 추가 구현한 부분:
# - 경고 횟수 누적 시스템 (warnings 딕셔너리)
# - 경고 3회 시 자동 타임아웃 처리
# - !경고, !경고초기화, !욕설목록 명령어
# - 관리자 권한 체크 및 오류 처리
# =============================================

import discord
from discord.ext import commands
import datetime

# =============================================
# 기본 설정
# =============================================

TOKEN = "여기에 토큰 입력"

# 욕설 목록 — 참고: owengaspard/discord.py-blocked-words-bot의 blockedWords 구조 활용
# https://github.com/owengaspard/discord.py-blocked-words-bot
BAD_WORDS = [
    "시발", "씨발", "병신", "개새끼", "지랄", "미친놈", "꺼져",
    "쓰레기", "닥쳐", "fuck", "shit", "bitch", "asshole"
]

# 경고 누적 횟수 저장 {유저ID: 경고횟수}
warnings = {}

# 경고 3회 시 타임아웃 시간 (분)
TIMEOUT_MINUTES = 10

# =============================================
# 봇 초기화
# =============================================

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# =============================================
# 욕설 감지 함수
# 참고: owengaspard/discord.py-blocked-words-bot의 단어 순회 감지 방식
# https://github.com/owengaspard/discord.py-blocked-words-bot
# =============================================

def contains_bad_word(text):
    """메시지에 욕설이 포함되어 있는지 확인"""
    text_lower = text.lower()
    for word in BAD_WORDS:
        if word in text_lower:
            return True
    return False

# =============================================
# 이벤트 핸들러
# =============================================

@bot.event
async def on_ready():
    print(f"봇 시작됨: {bot.user}")

@bot.event
async def on_message(message):
    # 봇 자신의 메시지는 무시
    if message.author.bot:
        return

    # 욕설 감지 — 참고: owengaspard/discord.py-blocked-words-bot
    if contains_bad_word(message.content):
        # 메시지 삭제
        await message.delete()

        # 경고 횟수 증가 (본인 구현)
        user_id = message.author.id
        warnings[user_id] = warnings.get(user_id, 0) + 1
        count = warnings[user_id]

        # 경고 메시지 전송 (본인 구현)
        if count < 3:
            await message.channel.send(
                f"{message.author.mention} 욕설이 감지되어 메시지가 삭제되었습니다. "
                f"(경고 {count}/3회)"
            )
        else:
            # 3회 이상 시 타임아웃 (본인 구현)
            try:
                duration = datetime.timedelta(minutes=TIMEOUT_MINUTES)
                await message.author.timeout(duration, reason="욕설 반복 사용")
                await message.channel.send(
                    f"{message.author.mention} 욕설을 반복 사용하여 "
                    f"{TIMEOUT_MINUTES}분간 타임아웃 처리되었습니다."
                )
                warnings[user_id] = 0
            except discord.Forbidden:
                await message.channel.send("타임아웃 권한이 없습니다. 봇 역할을 확인해주세요.")

    await bot.process_commands(message)

# =============================================
# 명령어 (본인 구현)
# =============================================

@bot.command(name="경고")
@commands.has_permissions(manage_messages=True)
async def check_warning(ctx, member: discord.Member):
    """특정 유저의 경고 횟수 확인 — 사용법: !경고 @유저"""
    count = warnings.get(member.id, 0)
    await ctx.send(f"{member.mention}의 현재 경고 횟수: {count}/3회")

@bot.command(name="경고초기화")
@commands.has_permissions(manage_messages=True)
async def reset_warning(ctx, member: discord.Member):
    """특정 유저의 경고 초기화 — 사용법: !경고초기화 @유저"""
    warnings[member.id] = 0
    await ctx.send(f"{member.mention}의 경고 횟수가 초기화되었습니다.")

@bot.command(name="욕설목록")
@commands.has_permissions(manage_messages=True)
async def show_bad_words(ctx):
    """등록된 욕설 목록 확인 — 사용법: !욕설목록"""
    word_list = ", ".join(f"`{w}`" for w in BAD_WORDS)
    await ctx.send(f"등록된 욕설 목록: {word_list}")

@check_warning.error
@reset_warning.error
async def permission_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("이 명령어는 관리자만 사용할 수 있습니다.")
    elif isinstance(error, commands.MemberNotFound):
        await ctx.send("해당 유저를 찾을 수 없습니다.")

# =============================================
# 봇 실행
# =============================================

bot.run(TOKEN)
