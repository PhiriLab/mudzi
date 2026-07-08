import unittest

from pamhi.sources.registry import load_registry


class RegistryTests(unittest.TestCase):
    def test_registry_loads_and_validates(self):
        sources = load_registry()
        self.assertIn("who-iris", sources)
        self.assertEqual(sources["who-iris"].harvest_protocol, "oai-pmh")

    def test_only_trusted_sources_are_active(self):
        for src in load_registry().values():
            if src.status == "active":
                self.assertEqual(src.trust_status, "trusted", src.id)


if __name__ == "__main__":
    unittest.main()
