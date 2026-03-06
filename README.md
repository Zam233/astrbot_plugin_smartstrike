# 🛡️ 智能打击 (SmartStrike)

![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)

![AstrBot](https://img.shields.io/badge/AstrBot-%3E%3D4.0.0-green.svg)

![Platform](https://img.shields.io/badge/Platform-aiocqhttp-lightgrey.svg)

![License](https://img.shields.io/badge/License-MIT-yellow.svg )

**智能打击** 是一个基于大语言模型 (LLM) 的 AstrBot 插件，旨在帮助群管理员自动分析聊天记录、总结发言内容，并识别违规行为。支持自动撤回消息、禁言违规用户，并提供灵活的白名单保护机制。**本插件仿照职专传媒群BOT红客制作。**

**本插件近乎完全使用AI 编写**。职专+AI>本科。兼容性、性能、安全性存在较大的提升空间。

---

## ✨ 主要功能

- 📊 **聊天内容总结**：自动分析最近 50 条聊天记录，按用户 ID 归类总结发言要点，快速了解群聊动态。
- 🔍 **违规智能检测**：利用 LLM 识别广告、恶意攻击、不当言论等违规内容。
- 🔨 **自动惩罚机制**：支持自动撤回违规消息，并对违规用户进行禁言（仅限支持的平台）。
- 🛡️ **双重白名单保护**：支持通过 WebUI 配置白名单，也支持通过指令动态添加/移除白名单，防止误伤。
- ⚙️ **灵活配置**：所有功能均可通过 WebUI 开关，包括是否启用惩罚、禁言时长、是否生成总结等。

---

## 📦 安装方法

### 方法一：WebUI 安装（推荐）
1. 打开 AstrBot 管理面板。
2. 进入 **插件市场** 或 **插件管理** 页面。
3. 选择 **上传插件**，将本插件的压缩包上传。
4. 点击 **重载/启用** 插件。

### 方法二：手动安装
1. 将插件文件夹重命名为 `astrbot_plugin_smart_strike`。
2. 放入 AstrBot 目录下的 `data/plugins/` 文件夹中。
3. 重启 AstrBot 或在 WebUI 中重载插件。

---

## ⚙️ 配置说明

插件安装后，请在 AstrBot WebUI 的 **插件配置** 页面找到 **智能打击分析** 进行设置。

| 配置项 | 类型 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- |
| `enable_punishment` | 布尔 | `false` | **启用自动惩罚**。开启后将尝试撤回消息和禁言用户（需机器人有管理员权限）。 |
| `ban_duration` | 整数 | `60` | **禁言时长**。单位：秒。当启用惩罚时生效。 |
| `enable_summary` | 布尔 | `true` | **启用聊天总结**。开启后分析报告将包含按用户区分的聊天内容总结。 |
| `whitelist` | 列表 | `[]` | **配置白名单**。在此填写用户 ID 列表，这些用户永远不会被惩罚。 |

---

## 🎮 使用指令

所有指令仅限 **管理员** 使用。

| 指令 | 参数 | 说明 | 示例 |
| :--- | :--- | :--- | :--- |
| `/智能打击` | 无 | 触发分析最近 50 条聊天记录。 | `/智能打击` |
| `/添加白名单` | `<user_id>` | 将用户添加到动态白名单。 | `/智能打击白名单添加 123456` |
| `/移除白名单` | `<user_id>` | 从动态白名单移除用户。 | `/智能打击白名单移除 123456` |
| `/白名单列表` | 无 | 查看当前配置白名单和动态白名单。 | `/智能打击白名单列表` |

> 💡 **提示**：如何获取用户 ID？
> * 在群聊中回复某人的消息，查看消息详情。
> * 或使用 AstrBot 内置指令 `/sid` 获取会话信息。

---

## 📝 使用示例

**管理员发送：**
```
/智能打击
```

**机器人回复：**
```
智能打击，正在分析中，，，

智能打击分析报告：
📝 聊天总结：
用户 123 讨论了周末聚会安排...
用户 456 表达了对某事件的看法...

⚠️ 共发现 2 条疑似违规消息。
违规详情：
- 用户 789: 发布广告信息
- 用户 101: 使用不当言论

🔨 执行操作：
✅ 已撤回用户 789 的消息 (原因：发布广告信息)
🔇 已禁言用户 789 60 秒
🛡️ 已跳过用户 101 (动态白名单保护) (原因：使用不当言论)
```

---

## ⚠️ 注意事项

1. **平台限制**：自动惩罚功能（撤回/禁言）仅在 `aiocqhttp` (QQ) 平台有效。其他平台仅生成分析报告。
2. **机器人权限**：执行撤回和禁言需要机器人在群内拥有 **管理员权限**，否则操作会失败。
3. **LLM 依赖**：插件依赖已配置的大模型提供商。请确保 AstrBot 已配置可用的 LLM。
4. **消息缓存**：插件仅分析最近 50 条消息缓存。重启 AstrBot 后缓存会清空，需重新积累消息。
5. **白名单优先级**：配置白名单（WebUI）优先级高于动态白名单（指令）。配置白名单中的用户无法通过指令移除。

---

## 🐛 常见问题

**Q: 为什么没有执行禁言？**
A: 请检查：

1. 是否开启了 `enable_punishment` 配置。
2. 机器人是否有群管理员权限。
3. 是否在 `aiocqhttp` 平台上运行。
4. 用户是否在白名单中。

**Q: 分析报告格式乱码？**
A: 可能是 LLM 返回的 JSON 格式不符合预期。请尝试更换更稳定的大模型提供商。

---

## 📄 许可证

本项目采用 [MIT 许可证](LICENSE)

```
Copyright (C) 2026 SqridmusZam

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
```