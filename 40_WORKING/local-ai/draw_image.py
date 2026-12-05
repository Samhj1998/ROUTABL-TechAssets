"""
title: 그림 그리기
description: Z-Image(로컬)로 그림을 만들어 채팅에 보여 준다. Open WebUI 내장 이미지 생성 기능을 그대로 부른다.
version: 1.0.0
"""


class Tools:
    def __init__(self):
        pass

    async def draw_image(self, prompt: str, size: str = "1024x1024", __request__=None, __user__=None,
                         __event_emitter__=None, __chat_id__=None, __message_id__=None, __metadata__=None,
                         __event_call__=None) -> str:
        """
        Draw (generate) a new image from a text description and show it in the chat.
        Use this whenever the user asks to draw, create, make or generate a picture, illustration or image (e.g. '다마스 그려줘', '일러스트 만들어줘').
        Write the prompt in detailed English for best quality.
        :param prompt: Detailed English description of the image to draw
        :param size: WIDTHxHEIGHT, e.g. "1024x1024" or "1280x720"
        """
        from open_webui.tools.builtin import generate_image
        return await generate_image(prompt, size, __request__, __user__, __event_emitter__,
                                    __chat_id__, __message_id__, __metadata__, __event_call__)
