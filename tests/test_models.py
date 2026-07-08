import unittest

from mudzi.models import LicenceFamily, ResourceRecord


def make_record(**overrides):
    base = dict(
        source_id="who-iris",
        native_id="oai:iris.who.int:10665/1",
        title="Test resource",
        url="https://iris.who.int/handle/10665/1",
    )
    base.update(overrides)
    return ResourceRecord(**base)


class ResourceRecordTests(unittest.TestCase):
    def test_valid_record_passes(self):
        make_record().validate()

    def test_empty_title_rejected(self):
        with self.assertRaises(ValueError):
            make_record(title="  ").validate()

    def test_non_link_url_rejected(self):
        with self.assertRaises(ValueError):
            make_record(url="not-a-url").validate()

    def test_transformable_licences(self):
        self.assertTrue(make_record(licence=LicenceFamily.CC_BY_NC_SA_IGO).transformable)
        self.assertTrue(make_record(licence=LicenceFamily.CC_BY).transformable)
        self.assertFalse(make_record(licence=LicenceFamily.ALL_RIGHTS_RESERVED).transformable)
        self.assertFalse(make_record(licence=LicenceFamily.UNKNOWN).transformable)


if __name__ == "__main__":
    unittest.main()
