import unittest

from mudzi.models import LicenceFamily
from mudzi.sources.registry import Source, load_registry


class RegistryTests(unittest.TestCase):
    def test_registry_loads_and_validates(self):
        sources = load_registry()
        self.assertIn("who-iris", sources)
        self.assertEqual(sources["who-iris"].harvest_protocol, "oai-pmh")

    def test_only_trusted_sources_are_active(self):
        for src in load_registry().values():
            if src.status == "active":
                self.assertEqual(src.trust_status, "trusted", src.id)


class SourceValidationTests(unittest.TestCase):
    def _source(self, **overrides) -> Source:
        fields = dict(
            id="x", name="X", org="O", harvest_protocol="api",
            endpoint="https://x", default_licence=LicenceFamily.UNKNOWN,
            trust_status="trusted", status="planned",
        )
        fields.update(overrides)
        return Source(**fields)

    def test_new_protocols_accepted(self):
        self._source(harvest_protocol="e-utilities").validate()
        self._source(harvest_protocol="api").validate()

    def test_unknown_protocol_rejected(self):
        with self.assertRaises(ValueError):
            self._source(harvest_protocol="ftp").validate()

    def test_unknown_trust_status_rejected(self):
        with self.assertRaises(ValueError):
            self._source(trust_status="mostly-fine").validate()

    def test_unknown_status_rejected(self):
        with self.assertRaises(ValueError):
            self._source(status="dormant").validate()

    def test_active_requires_trusted(self):
        with self.assertRaises(ValueError):
            self._source(status="active", trust_status="pending-review").validate()


if __name__ == "__main__":
    unittest.main()
