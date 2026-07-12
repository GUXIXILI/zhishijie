"""
聊天服务 - WebSocket管理与消息处理

职责：
- WebSocket连接管理
- 消息广播（世界/组队/私聊）
- 消息历史查询
"""

import json
import logging
from typing import Dict, Set
from fastapi import WebSocket, WebSocketDisconnect

from backend.dal import message_dal

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    WebSocket连接管理器

    管理所有活跃的WebSocket连接，按频道分组
    """

    def __init__(self):
        # 频道 -> 用户UID -> WebSocket连接
        self.connections: Dict[str, Dict[str, WebSocket]] = {}
        # 用户UID -> 所在频道列表
        self.user_channels: Dict[str, Set[str]] = {}

    async def connect(self, websocket: WebSocket, user_uid: str, channel: str):
        """
        建立WebSocket连接

        Args:
            websocket: WebSocket连接
            user_uid: 用户UID
            channel: 频道标识（格式：channel_type:channel_id）
        """
        await websocket.accept()

        if channel not in self.connections:
            self.connections[channel] = {}
        self.connections[channel][user_uid] = websocket

        if user_uid not in self.user_channels:
            self.user_channels[user_uid] = set()
        self.user_channels[user_uid].add(channel)

    async def disconnect(self, user_uid: str, channel: str):
        """
        断开WebSocket连接

        Args:
            user_uid: 用户UID
            channel: 频道标识
        """
        if channel in self.connections and user_uid in self.connections[channel]:
            del self.connections[channel][user_uid]
            if not self.connections[channel]:
                del self.connections[channel]

        if user_uid in self.user_channels:
            self.user_channels[user_uid].discard(channel)
            if not self.user_channels[user_uid]:
                del self.user_channels[user_uid]

    async def disconnect_user(self, user_uid: str):
        """断开用户所有连接"""
        if user_uid in self.user_channels:
            channels = list(self.user_channels[user_uid])
            for channel in channels:
                await self.disconnect(user_uid, channel)

    async def broadcast(self, channel: str, message: dict, exclude_uid: str = None):
        """
        向频道内所有连接广播消息

        Args:
            channel: 频道标识
            message: 消息字典
            exclude_uid: 排除的用户UID（不发送给自己）
        """
        if channel not in self.connections:
            return

        for uid, ws in self.connections[channel].items():
            if exclude_uid and uid == exclude_uid:
                continue
            try:
                await ws.send_json(message)
            except Exception:
                pass

    async def send_to_user(self, user_uid: str, channel: str, message: dict):
        """
        向指定用户发送消息

        Args:
            user_uid: 目标用户UID
            channel: 频道标识
            message: 消息字典
        """
        if channel in self.connections and user_uid in self.connections[channel]:
            try:
                await self.connections[channel][user_uid].send_json(message)
            except Exception:
                pass

    def get_channel_users(self, channel: str) -> list:
        """获取频道内所有用户UID"""
        if channel in self.connections:
            return list(self.connections[channel].keys())
        return []


# 全局连接管理器实例
manager = ConnectionManager()


async def handle_websocket(websocket: WebSocket, user_uid: str, channel_type: str, channel_id: str):
    """
    处理WebSocket连接生命周期

    Args:
        websocket: WebSocket连接
        user_uid: 用户UID
        channel_type: 频道类型（world/team/private）
        channel_id: 频道ID
    """
    channel = f"{channel_type}:{channel_id}"

    await manager.connect(websocket, user_uid, channel)

    try:
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                content = msg.get("content", "")

                if not content or not content.strip():
                    continue

                # 保存消息到数据库，返回完整记录（含真实 created_at）
                try:
                    msg_record = await message_dal.insert_message(
                        channel_type=channel_type,
                        channel_id=channel_id,
                        sender_uid=user_uid,
                        content=content
                    )
                except Exception as e:
                    logger.exception("保存消息到数据库失败: channel=%s sender=%s", channel, user_uid)
                    await websocket.send_json({"error": True, "message": "消息保存失败，请重试"})
                    continue

                if not msg_record:
                    logger.warning("消息插入后未回查到记录: channel=%s sender=%s", channel, user_uid)
                    continue

                # 构建广播消息（补充前端展示所需字段）
                broadcast_msg = {
                    "id": msg_record["id"],
                    "type": "message",
                    "channel_type": channel_type,
                    "channel_id": channel_id,
                    "sender_id": user_uid,
                    "sender_uid": user_uid,
                    "sender_name": msg_record.get("sender_name", ""),
                    "sender_avatar": msg_record.get("sender_avatar", ""),
                    "content": content,
                    "created_at": msg_record["created_at"]
                }

                # 广播消息（捕获异常避免单个客户端失败影响连接）
                try:
                    await manager.broadcast(channel, broadcast_msg)
                except Exception as e:
                    logger.exception("广播消息失败: channel=%s sender=%s", channel, user_uid)

            except json.JSONDecodeError:
                await websocket.send_json({"error": True, "message": "消息格式错误"})
            except Exception as e:
                logger.exception("处理 WebSocket 消息时发生未知错误: channel=%s sender=%s", channel, user_uid)
                # 不抛出异常，保持 while True 循环和连接

    except WebSocketDisconnect:
        await manager.disconnect(user_uid, channel)


async def get_chat_history(channel_type: str, channel_id: str,
                           limit: int = 50, before_id: int = None) -> list:
    """
    获取聊天历史

    Args:
        channel_type: 频道类型
        channel_id: 频道ID
        limit: 返回数量
        before_id: 翻页游标

    Returns:
        消息列表
    """
    messages = await message_dal.get_channel_history(
        channel_type=channel_type,
        channel_id=channel_id,
        limit=limit,
        before_id=before_id
    )
    # 反转顺序，使最早的消息在前
    messages.reverse()
    return messages