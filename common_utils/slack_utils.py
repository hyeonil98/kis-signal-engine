import os

import slack_sdk
from dotenv import load_dotenv

load_dotenv()

def slack_send_msg(msg, channel, mention=False):
    bot_user_oauth_token = os.getenv("SLACK_KEY")

    client = slack_sdk.WebClient(token=bot_user_oauth_token)
    # 일반 메시지 전송
    response = client.chat_postMessage(
        channel=channel,
        text=msg
    )

    if mention is True:
        # 맨션으로 전송
        user_id = "lee"
        slack_msg = f'<@{user_id}> {msg}'
        response = client.chat_postMessage(
            channel=channel,
            text=msg
        )