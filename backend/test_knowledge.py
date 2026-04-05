#!/usr/bin/env python
"""测试知识库匹配和 AI 提示词"""
import sys
sys.path.insert(0, '/app')

from app.database import SessionLocal
from app.services import knowledge, ai_qwen

db = SessionLocal()

print("=" * 60)
print("知识库匹配测试")
print("=" * 60)

# 测试场景1：智能手表 + 保修 + "屏幕碎了"
print("\n【测试1】产品: smartwatch, 问题: warranty, 用户输入: '屏幕碎了'")
hits = knowledge.search_knowledge(db, "smartwatch", "warranty", "屏幕碎了")
print(f"匹配到 {len(hits)} 条知识库条目:")
for i, h in enumerate(hits, 1):
    print(f"{i}. {h.title}")
    print(f"   关键词: {h.keywords}")
    print(f"   答案: {h.answer}")

# 测试场景2：笔记本 + 故障提问 + "电池不耐用"
print("\n【测试2】产品: laptop, 问题: fault_qa, 用户输入: '电池不耐用'")
hits = knowledge.search_knowledge(db, "laptop", "fault_qa", "电池不耐用")
print(f"匹配到 {len(hits)} 条知识库条目:")
for i, h in enumerate(hits, 1):
    print(f"{i}. {h.title}")
    print(f"   关键词: {h.keywords}")
    print(f"   答案: {h.answer}")

# 测试 AI 提示词构建
print("\n" + "=" * 60)
print("AI 提示词测试")
print("=" * 60)

snippets = [f"【{h.title}】\n{h.answer}" for h in hits[:5]]
system_prompt = ai_qwen.build_system_prompt("laptop", "fault_qa", snippets)
print("\n系统提示词:")
print(system_prompt)

db.close()
