"""
creative_agent 的不联网回归测试。

目标：
1. 锁住 "测评类 brief 至少要有 1 套测评互动方案" 这条已知风险
2. 锁住基础结构校验（proposal_id / case_id / 跨品类 / 题材分布）
"""

import unittest

from src.creative_agent import _validate_proposals_data


def _mock_cases_library():
    """最小案例库，只保留校验会用到的 case_id。"""
    return {
        "cases": [
            {"id": "case_002"},
            {"id": "case_009"},
            {"id": "case_017"},
            {"id": "case_018"},
            {"id": "case_019"},
        ]
    }


def _quiz_brief():
    """最小测评类 brief。"""
    return {
        "category": "工具",
        "sub_category": "命理玄学测评",
        "core_gameplay_tags": ["每日抽签", "八字命盘"],
        "references": ["MBTI 性格测试"],
        "additional_notes": "广告走纯测评互动形式，3-6 题出人格/命格结果。",
    }


def _proposal(
    proposal_id,
    *,
    playstyle,
    cross_category,
    cases,
    title=None,
    core_insight=None,
    visual_style="新中式插画",
):
    """
    构造最小合法 proposal，便于覆盖不同校验分支。
    """
    return {
        "proposal_id": proposal_id,
        "title": title or f"{proposal_id} 标题",
        "core_insight": core_insight or f"{proposal_id} 洞察",
        "playstyle_one_liner": playstyle,
        "cross_category_inspiration": cross_category,
        "timeline": [
            {
                "stage": "0-3s",
                "scene": playstyle,
                "player_action": "点击开始",
                "emotion": "好奇",
            }
        ],
        "hook": {"timing": "第2秒", "visual": "test", "audio": "test", "suspense": "test"},
        "emotion_curve": [{"stage": "0-5s", "emotion": "好奇", "trigger": "test"}],
        "cta": {
            "timing": "第35秒",
            "visual": "test",
            "copies": ["A", "B", "C"],
        },
        "fail_design": {"strategy": "test", "purpose": "test"},
        "visual_style": visual_style,
        "asset_complexity": {"characters": 1, "scenes": 1, "animations": 1, "sounds": 1},
        "estimated_size_mb": 4.2,
        "size_tier": "standard",
        "referenced_cases": cases,
    }


class CreativeAgentValidationTests(unittest.TestCase):
    def test_quiz_brief_requires_at_least_one_quiz_interactive_proposal(self):
        """
        已知风险回归：
        测评类 brief 不能 3 套都退化成擦除/翻牌/拖盘这类单段交互。
        """
        proposals_data = {
            "proposals": [
                _proposal(
                    "P001",
                    playstyle="擦除墨雾揭示命格卡，看到被遮挡的正缘字段",
                    cross_category="借鉴 case_009 的多层揭秘",
                    cases=["case_009"],
                ),
                _proposal(
                    "P002",
                    playstyle="翻牌抽签揭示今日运势，金光一闪出现命格关键词",
                    cross_category="借鉴 case_018 的神秘氛围",
                    cases=["case_018"],
                ),
                _proposal(
                    "P003",
                    playstyle="拖动八卦盘指针到星座位置，停下后显示命格标签",
                    cross_category="无",
                    cases=["case_019"],
                ),
            ]
        }

        errors = _validate_proposals_data(_quiz_brief(), proposals_data, _mock_cases_library())

        self.assertTrue(
            any("测评互动类" in err and "多题选择" in err for err in errors),
            msg=f"预期命中测评形态校验，实际 errors={errors}",
        )

    def test_quiz_brief_with_one_quiz_interactive_proposal_passes_core_validation(self):
        """
        正常测评类输出：只要 3 套里至少 1 套满足“多题选择 → 出结果”，就不该被误伤。
        """
        proposals_data = {
            "proposals": [
                _proposal(
                    "P001",
                    playstyle="3道生活场景选择题，选完揭示你的入梦人格类型结果",
                    cross_category="借鉴 case_017 的测评互动形态",
                    cases=["case_017", "case_019"],
                    core_insight="3 道题选择后出人格结果页，鼓励截图分享。",
                ),
                _proposal(
                    "P002",
                    playstyle="修复破碎器物，拼好后苏醒器灵并显示命格诗句",
                    cross_category="借鉴 case_002 的治愈反差",
                    cases=["case_002"],
                ),
                _proposal(
                    "P003",
                    playstyle="命轮旋转后点选三张卡片，最后生成命盘并遮挡关键字段",
                    cross_category="借鉴 case_009 的悬念缺口",
                    cases=["case_009"],
                ),
            ]
        }

        errors = _validate_proposals_data(_quiz_brief(), proposals_data, _mock_cases_library())
        self.assertEqual(errors, [], msg=f"不应误伤合法输出，实际 errors={errors}")

    def test_validation_rejects_excessive_military_distribution(self):
        """
        按 prompt 的硬约束，最多只允许 1 套仍停留在军事/末日/战争语境里。
        """
        non_quiz_brief = {
            "category": "SLG",
            "sub_category": "策略",
            "additional_notes": "",
        }
        proposals_data = {
            "proposals": [
                _proposal(
                    "P001",
                    playstyle="拖拽手雷炸敌军营地，保住基地防线",
                    cross_category="借鉴 case_009 的悬念节奏",
                    cases=["case_009"],
                ),
                _proposal(
                    "P002",
                    playstyle="调度部队撤离末日战场，护送 convoy 到安全区",
                    cross_category="借鉴 case_002 的反差结构",
                    cases=["case_002"],
                ),
                _proposal(
                    "P003",
                    playstyle="经营深夜咖啡馆，在爆单中保持效率与秩序",
                    cross_category="借鉴 case_019 的代入感",
                    cases=["case_019"],
                ),
            ]
        }

        errors = _validate_proposals_data(
            non_quiz_brief,
            proposals_data,
            _mock_cases_library(),
        )

        self.assertTrue(
            any("军事/末日/战争语境" in err for err in errors),
            msg=f"预期命中题材分布校验，实际 errors={errors}",
        )


if __name__ == "__main__":
    unittest.main()
