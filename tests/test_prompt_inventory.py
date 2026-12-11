import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prompt_inventory.py"
SPEC = importlib.util.spec_from_file_location("prompt_inventory", SCRIPT)
assert SPEC is not None
assert SPEC.loader is not None
INVENTORY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INVENTORY)


class PromptInventoryTests(unittest.TestCase):
    def test_skill_frontmatter_is_separated_from_lazy_body(self):
        text = "---\nname: demo\ndescription: Do one task\n---\nBody text\n"
        metadata_chars, body_chars = INVENTORY.skill_sizes(text)
        self.assertEqual(metadata_chars, len("demo") + len("Do one task"))
        self.assertEqual(body_chars, len("Body text\n"))

    def test_inventory_separates_instructions_metadata_body_agents_and_config(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "AGENTS.md").write_text("Rules", encoding="utf-8")
            skills = root / ".opencode" / "skills" / "demo"
            skills.mkdir(parents=True)
            (skills / "SKILL.md").write_text(
                "---\nname: demo\ndescription: Do one task\n---\nBody\n",
                encoding="utf-8",
            )
            agents = root / ".opencode" / "agents"
            agents.mkdir(parents=True)
            (agents / "review.md").write_text("Agent prompt", encoding="utf-8")
            (root / ".opencode" / "opencode.jsonc").write_text("{}", encoding="utf-8")

            result = INVENTORY.inventory(root)

        self.assertEqual(result["instruction_chars"], len("Rules"))
        self.assertEqual(result["skill_metadata_chars"], len("demo") + len("Do one task"))
        self.assertEqual(result["skill_body_chars_on_demand"], len("Body\n"))
        self.assertEqual(result["agent_definition_chars"], len("Agent prompt"))
        self.assertEqual(result["config_chars"], 2)

    def test_inventory_skips_symlinked_skill_and_config(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            skill_dir = root / ".opencode" / "skills" / "demo"
            skill_dir.mkdir(parents=True)
            real = skill_dir / "real.md"
            real.write_text("---\nname: demo\ndescription: Demo\n---\nBody\n", encoding="utf-8")
            (skill_dir / "SKILL.md").symlink_to(real)
            config = root / ".opencode" / "opencode.jsonc"
            config.parent.mkdir(parents=True, exist_ok=True)
            config_target = root / "config.jsonc"
            config_target.write_text("{}", encoding="utf-8")
            config.symlink_to(config_target)

            result = INVENTORY.inventory(root)

        self.assertEqual(result["skills"], 0)
        self.assertEqual(result["config_chars"], 0)


if __name__ == "__main__":
    unittest.main()
