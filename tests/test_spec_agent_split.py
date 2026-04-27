"""
spec_agent 的 Markdown / JSON 切分与脏 JSON 修复测试。
"""

import unittest

from src.spec_agent import _split_spec_and_config


class SpecAgentSplitTests(unittest.TestCase):
    def test_split_standard_config_block(self):
        raw = """## 一、标题

正文内容。

---CONFIG-JSON---
```json
{
  "template_id": "TPL_QUIZ_HTML",
  "template_reason": "多题选择后产出结果页",
  "params": {
    "theme": "mystic"
  }
}
```
"""
        md, config, info = _split_spec_and_config(raw)

        self.assertTrue(info["parse_ok"])
        self.assertEqual(config["template_id"], "TPL_QUIZ_HTML")
        self.assertNotIn("CONFIG-JSON", md)

    def test_split_repairs_control_characters_inside_json_strings(self):
        raw = """## 十四、埋点建议

正文结束。

## 附加结构化输出

```
---CONFIG-JSON---
```json
{
  "template_id": "TPL_QUIZ_HTML",
  "template_reason": "多题选择
再展示结果",
  "params": {
    "cta_text": "测完查看
你的命格"
  }
}
```
"""
        md, config, info = _split_spec_and_config(raw)

        self.assertTrue(info["parse_ok"])
        self.assertEqual(config["template_reason"], "多题选择\n再展示结果")
        self.assertEqual(config["params"]["cta_text"], "测完查看\n你的命格")
        self.assertNotIn("附加结构化输出", md)
        self.assertFalse(md.rstrip().endswith("```"))

    def test_split_falls_back_when_json_fence_is_missing(self):
        raw = """## 正文

内容结束。

## 附加结构化输出

```
---CONFIG-JSON---
{
  "template_id": "TPL_QUIZ_HTML",
  "template_reason": "没有 json 围栏也要尽量解析",
  "params": {
    "result_style": "ink"
  }
}
"""
        md, config, info = _split_spec_and_config(raw)

        self.assertTrue(info["parse_ok"])
        self.assertEqual(config["params"]["result_style"], "ink")
        self.assertNotIn("附加结构化输出", md)

    def test_split_repairs_missing_commas_between_lines(self):
        raw = """## 正文

内容结束。

---CONFIG-JSON---
```json
{
  "template_id": "TPL_QUIZ_HTML"
  "template_reason": "缺了逗号也尽量修回来"
  "params": {
    "theme": "ink"
  }
  "size_budget": {
    "tier": "standard_5mb"
  }
}
```
"""
        md, config, info = _split_spec_and_config(raw)

        self.assertTrue(info["parse_ok"])
        self.assertEqual(info["parse_mode"], "comma_fixed")
        self.assertEqual(config["template_reason"], "缺了逗号也尽量修回来")
        self.assertEqual(config["size_budget"]["tier"], "standard_5mb")
        self.assertNotIn("CONFIG-JSON", md)

    def test_split_repairs_inner_quotes_in_string_values(self):
        raw = """## 正文

内容结束。

---CONFIG-JSON---
```json
{
  "template_id": "TPL_DRAG",
  "template_reason": "启用 android:hardwareAccelerated="true" 以减少卡顿",
  "params": {
    "engine": "canvas"
  }
}
```
"""
        _md, config, info = _split_spec_and_config(raw)

        self.assertTrue(info["parse_ok"])
        self.assertEqual(
            config["template_reason"],
            '启用 android:hardwareAccelerated="true" 以减少卡顿',
        )


if __name__ == "__main__":
    unittest.main()
