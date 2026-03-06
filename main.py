import json
import asyncio
from collections import defaultdict
from typing import List, Dict, Any, Set

from astrbot.api.event import filter, AstrMessageEvent, MessageEventResult
from astrbot.api.star import Context, Star, register
from astrbot.api import logger
from astrbot.api.event import filter as event_filter

# 定义消息缓存结构
class MessageCacheItem:
    def __init__(self, message_id: str, user_id: str, group_id: str, content: str, platform: str):
        self.message_id = message_id
        self.user_id = user_id
        self.group_id = group_id
        self.content = content
        self.platform = platform

# 修正点：@register 需要传入 name, author, desc, version 以避免加载错误
@register("astrbot_plugin_smart_strike", "YourName", "智能打击分析插件", "1.4.0")
class SmartStrikePlugin(Star):
    def __init__(self, context: Context, config: dict):
        super().__init__(context)
        self.config = config
        # 内存缓存：key=umo (会话 ID), value=list[MessageCacheItem]
        self.message_cache: Dict[str, List[MessageCacheItem]] = defaultdict(list)
        self.cache_limit = 50
        # 白名单缓存 (内存) - 分为配置白名单和动态白名单
        self.config_whitelist: Set[str] = set()  # 从配置文件加载
        self.dynamic_whitelist: Set[str] = set()  # 从 KV 存储加载（指令添加）
        # 白名单存储键名
        self.whitelist_key = "smart_strike_whitelist"

    async def _load_dynamic_whitelist(self):
        """从 KV 存储加载动态白名单"""
        try:
            whitelist = await self.get_kv_data(self.whitelist_key, [])
            self.dynamic_whitelist = set(whitelist)
            logger.info(f"智能打击动态白名单已加载，共 {len(self.dynamic_whitelist)} 人")
        except Exception as e:
            logger.error(f"加载动态白名单失败：{e}")
            self.dynamic_whitelist = set()

    async def _save_dynamic_whitelist(self):
        """保存动态白名单到 KV 存储"""
        try:
            await self.put_kv_data(self.whitelist_key, list(self.dynamic_whitelist))
            logger.info(f"智能打击动态白名单已保存，共 {len(self.dynamic_whitelist)} 人")
        except Exception as e:
            logger.error(f"保存动态白名单失败：{e}")

    def _load_config_whitelist(self):
        """从配置文件加载配置白名单"""
        try:
            whitelist = self.config.get("whitelist", [])
            self.config_whitelist = set(str(uid) for uid in whitelist)
            logger.info(f"智能打击配置白名单已加载，共 {len(self.config_whitelist)} 人")
        except Exception as e:
            logger.error(f"加载配置白名单失败：{e}")
            self.config_whitelist = set()

    def _get_full_whitelist(self) -> Set[str]:
        """获取完整白名单（配置 + 动态）"""
        return self.config_whitelist | self.dynamic_whitelist

    def _is_in_whitelist(self, user_id: str) -> bool:
        """检查用户是否在白名单中"""
        return str(user_id) in self._get_full_whitelist()

    async def initialize(self):
        """插件初始化时加载白名单"""
        self._load_config_whitelist()
        await self._load_dynamic_whitelist()

    @filter.event_message_type(event_filter.EventMessageType.ALL)
    async def on_message(self, event: AstrMessageEvent):
        """
        监听所有消息，维护最近 50 条消息的缓存，用于后续获取 message_id 等元数据。
        """
        try:
            umo = event.unified_msg_origin
            # 获取消息内容文本
            content = event.message_str
            if not content:
                return # 忽略空消息
            
            # 获取关键元数据
            message_id = getattr(event.message_obj, 'message_id', None)
            sender_id = event.get_sender_id()
            group_id = getattr(event.message_obj, 'group_id', "")
            platform = event.get_platform_name()

            if not message_id:
                return # 没有 message_id 无法撤回，不缓存

            # 创建缓存项
            item = MessageCacheItem(
                message_id=message_id,
                user_id=str(sender_id),
                group_id=str(group_id) if group_id else "",
                content=content,
                platform=platform
            )

            # 更新缓存
            cache_list = self.message_cache[umo]
            cache_list.append(item)
            # 保持最近 50 条
            if len(cache_list) > self.cache_limit:
                cache_list.pop(0)
                
        except Exception as e:
            # 缓存失败不应影响主消息流程
            logger.warning(f"智能打击插件消息缓存失败：{e}")

    @filter.command("添加白名单")
    @filter.permission_type(filter.PermissionType.ADMIN)
    async def whitelist_add(self, event: AstrMessageEvent, user_id: str):
        """
        添加用户到智能打击白名单（动态）
        用法：/添加白名单 <user_id>
        """
        try:
            user_id = str(user_id)
            # 检查是否已在配置白名单中
            if user_id in self.config_whitelist:
                yield event.plain_result(f"⚠️ 用户 {user_id} 已在配置白名单中，无需重复添加。")
                return
            
            if user_id in self.dynamic_whitelist:
                yield event.plain_result(f"用户 {user_id} 已在动态白名单中。")
                return
            
            self.dynamic_whitelist.add(user_id)
            await self._save_dynamic_whitelist()
            yield event.plain_result(f"✅ 已将用户 {user_id} 添加到智能打击动态白名单。")
        except Exception as e:
            logger.error(f"添加白名单失败：{e}")
            yield event.plain_result(f"添加白名单失败：{str(e)}")

    @filter.command("移除白名单")
    @filter.permission_type(filter.PermissionType.ADMIN)
    async def whitelist_remove(self, event: AstrMessageEvent, user_id: str):
        """
        从智能打击白名单移除用户（动态）
        用法：/移除白名单 <user_id>
        """
        try:
            user_id = str(user_id)
            # 检查是否在配置白名单中
            if user_id in self.config_whitelist:
                yield event.plain_result(f"⚠️ 用户 {user_id} 在配置白名单中，无法通过指令移除，请在 WebUI 配置中修改。")
                return
            
            if user_id not in self.dynamic_whitelist:
                yield event.plain_result(f"用户 {user_id} 不在动态白名单中。")
                return
            
            self.dynamic_whitelist.remove(user_id)
            await self._save_dynamic_whitelist()
            yield event.plain_result(f"✅ 已将用户 {user_id} 从智能打击动态白名单移除。")
        except Exception as e:
            logger.error(f"移除白名单失败：{e}")
            yield event.plain_result(f"移除白名单失败：{str(e)}")

    @filter.command("白名单列表")
    @filter.permission_type(filter.PermissionType.ADMIN)
    async def whitelist_list(self, event: AstrMessageEvent):
        """
        查看智能打击白名单列表
        用法：/智能打击白名单列表
        """
        try:
            config_list = sorted(self.config_whitelist)
            dynamic_list = sorted(self.dynamic_whitelist)
            
            if not config_list and not dynamic_list:
                yield event.plain_result("📋 智能打击白名单为空。")
                return
            
            report = "📋 智能打击白名单：\n\n"
            
            if config_list:
                report += f"🔧 配置白名单（WebUI 配置，共{len(config_list)}人）：\n"
                report += "\n".join([f"  - {uid}" for uid in config_list[:10]])  # 最多显示 10 个
                if len(config_list) > 10:
                    report += f"\n  ... 还有 {len(config_list) - 10} 人"
                report += "\n\n"
            
            if dynamic_list:
                report += f"💬 动态白名单（指令添加，共{len(dynamic_list)}人）：\n"
                report += "\n".join([f"  - {uid}" for uid in dynamic_list[:10]])  # 最多显示 10 个
                if len(dynamic_list) > 10:
                    report += f"\n  ... 还有 {len(dynamic_list) - 10} 人"
            
            yield event.plain_result(report)
        except Exception as e:
            logger.error(f"查看白名单失败：{e}")
            yield event.plain_result(f"查看白名单失败：{str(e)}")

    @filter.command("智能打击")
    @filter.permission_type(filter.PermissionType.ADMIN)
    async def smart_strike(self, event: AstrMessageEvent):
        """
        管理员指令：智能打击
        分析过往 50 条聊天记录，总结内容并区分账号，根据配置执行惩罚。
        """
        umo = event.unified_msg_origin
        platform = event.get_platform_name()

        # 1. 检查配置
        enable_punishment = self.config.get("enable_punishment", False)
        ban_duration = self.config.get("ban_duration", 60)
        enable_summary = self.config.get("enable_summary", True)

        # 2. 发送即时反馈
        try:
            await event.send(event.plain_result("智能打击，正在分析中，，，"))
        except Exception as e:
            logger.error(f"发送反馈消息失败：{e}")

        try:
            # 3. 获取缓存的历史记录
            history_cache = self.message_cache.get(umo, [])
            if not history_cache:
                yield event.plain_result("当前会话没有足够的历史消息缓存，无法进行分析。")
                return

            # 4. 构造发送给 LLM 的文本
            # 为了能让 LLM 区分账号，我们带上用户 ID
            history_text_list = []
            for idx, msg_item in enumerate(history_cache):
                # 格式：[索引] 用户 ID: 内容
                history_text_list.append(f"[{idx}] 用户:{msg_item.user_id} 内容:{msg_item.content}")
            
            history_str = "\n".join(history_text_list)

            # 5. 获取当前使用的 LLM 提供商 ID
            provider_id = await self.context.get_current_chat_provider_id(umo=umo)
            if not provider_id:
                yield event.plain_result("未配置可用的大模型提供商，无法分析。")
                return

            # 6. 构造分析提示词，要求返回 JSON 格式 (包含总结和违规)
            summary_instruction = ""
            if enable_summary:
                summary_instruction = (
                    "1. **聊天总结**: 请简要总结这段聊天记录的主要内容，"
                    "并按用户 ID 归类每个人的发言要点（例如：用户 123 讨论了...，用户 456 表达了...）。"
                )
            else:
                summary_instruction = "1. **聊天总结**: 不需要总结，请填写空字符串。"

            analysis_prompt = (
                "你是一个群聊管理员助手。请分析以下聊天记录片段（最近 50 条）。\n"
                f"{summary_instruction}\n"
                "2. **违规检测**: 识别其中包含违规、广告、恶意攻击、不当言论的消息。\n"
                "请直接返回一个 JSON 对象，格式如下：\n"
                "{\n"
                "  \"summary\": \"总结文本字符串\",\n"
                "  \"violations\": [{\"index\": 消息索引整数，\"user_id\": \"用户 ID\", \"reason\": \"违规原因\"}]\n"
                "}\n"
                "如果没有违规消息，violations 返回空列表 []。\n"
                "不要输出任何 Markdown 标记或额外文字，只输出 JSON。\n"
                "聊天记录如下：\n"
                f"{history_str}"
            )

            # 7. 调用 LLM 进行分析
            llm_resp = await self.context.llm_generate(
                chat_provider_id=provider_id,
                prompt=analysis_prompt
            )

            if not llm_resp or not hasattr(llm_resp, 'completion_text'):
                yield event.plain_result("大模型返回内容为空。")
                return

            result_text = llm_resp.completion_text
            
            # 8. 解析 LLM 返回的 JSON
            summary_text = ""
            violation_list = []
            try:
                # 清理可能的 Markdown 代码块标记
                clean_text = result_text.replace("```json", "").replace("```", "").strip()
                data = json.loads(clean_text)
                summary_text = data.get("summary", "")
                violation_list = data.get("violations", [])
            except json.JSONDecodeError:
                logger.warning(f"LLM 返回格式解析失败：{result_text}")
                # 尝试作为纯文本报告返回
                yield event.plain_result(f"分析完成（无法解析具体格式）：\n{result_text}")
                return

            # 9. 执行惩罚措施 (如果配置开启)
            punishment_report = []
            if enable_punishment and platform == "aiocqhttp":
                # 需要获取 event.bot 来调用 OneBot API
                bot_client = getattr(event, 'bot', None)
                
                if bot_client:
                    for item in violation_list:
                        idx = item.get("index")
                        v_user_id = str(item.get("user_id", ""))
                        reason = item.get("reason", "未知原因")
                        
                        # 🛡️ 白名单检查：如果用户在白名单中，跳过惩罚
                        if self._is_in_whitelist(v_user_id):
                            # 判断是哪种白名单
                            if v_user_id in self.config_whitelist:
                                punishment_report.append(f"🛡️ 已跳过用户 {v_user_id} (配置白名单保护) (原因:{reason})")
                            else:
                                punishment_report.append(f"🛡️ 已跳过用户 {v_user_id} (动态白名单保护) (原因:{reason})")
                            continue
                        
                        if idx is not None and 0 <= idx < len(history_cache):
                            cached_msg = history_cache[idx]
                            
                            # 撤回消息
                            try:
                                await bot_client.api.call_action(
                                    'delete_msg', 
                                    message_id=cached_msg.message_id
                                )
                                punishment_report.append(f"✅ 已撤回用户 {v_user_id} 的消息 (原因:{reason})")
                            except Exception as e:
                                logger.error(f"撤回消息失败 {cached_msg.message_id}: {e}")
                                punishment_report.append(f"❌ 撤回失败 (原因:{reason})")

                            # 禁言用户 (每个用户只禁言一次)
                            # 简单去重
                            if not any(v_user_id in p for p in punishment_report if "禁言" in p):
                                if cached_msg.group_id: # 仅在群聊中禁言
                                    try:
                                        await bot_client.api.call_action(
                                            'group_ban',
                                            group_id=cached_msg.group_id,
                                            user_id=v_user_id,
                                            duration=ban_duration
                                        )
                                        punishment_report.append(f"🔇 已禁言用户 {v_user_id} {ban_duration}秒")
                                    except Exception as e:
                                        logger.error(f"禁言失败 {v_user_id}: {e}")
                else:
                    punishment_report.append("⚠️ 无法获取 Bot 客户端，无法执行惩罚操作。")
            elif enable_punishment and platform != "aiocqhttp":
                punishment_report.append(f"⚠️ 当前平台 {platform} 不支持自动惩罚功能。")

            # 10. 生成最终报告
            report_content = "智能打击分析报告：\n"
            
            if enable_summary and summary_text:
                report_content += f"📝 聊天总结：\n{summary_text}\n\n"
            
            report_content += f"⚠️ 共发现 {len(violation_list)} 条疑似违规消息。\n"
            if violation_list:
                report_content += "违规详情：\n"
                for item in violation_list:
                    report_content += f"- 用户 {item.get('user_id')}: {item.get('reason')}\n"
            
            if punishment_report:
                report_content += "\n🔨 执行操作：\n" + "\n".join(punishment_report)
            
            yield event.plain_result(report_content)

        except Exception as e:
            logger.error(f"智能打击插件执行错误：{e}", exc_info=True)
            yield event.plain_result(f"分析过程中发生错误：{str(e)}")

    async def terminate(self):
        """插件卸载时的清理工作"""
        self.message_cache.clear()
        logger.info("智能打击插件已卸载")