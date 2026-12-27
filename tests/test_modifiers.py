import unittest

from modifiercheck import modifiers as mod


class TableTests(unittest.TestCase):
    def test_table_is_not_empty(self):
        self.assertGreater(len(mod.KNOWN), 50)

    def test_every_entry_has_a_description(self):
        for code, description in mod.KNOWN.items():
            self.assertTrue(description.strip(), code)
            self.assertLessEqual(len(code), 2, code)

    def test_well_known_modifiers(self):
        for code in ("25", "26", "50", "51", "59", "TC", "LT", "RT", "XE", "XU", "95"):
            self.assertIn(code, mod.KNOWN, code)

    def test_describe_is_case_insensitive(self):
        self.assertEqual(mod.describe("xe"), "Separate encounter, distinct service")

    def test_describe_unknown(self):
        self.assertIsNone(mod.describe("ZZ"))

    def test_is_known(self):
        self.assertTrue(mod.is_known("59"))
        self.assertFalse(mod.is_known("ZZ"))

    def test_all_modifiers_sorted(self):
        listed = mod.all_modifiers()
        self.assertEqual([item.code for item in listed], sorted(mod.KNOWN))

    def test_x_modifiers_are_known(self):
        for code in mod.X_MODIFIERS:
            self.assertIn(code, mod.KNOWN, code)


class SplitTests(unittest.TestCase):
    def test_single(self):
        self.assertEqual(mod.split_modifiers("25"), ["25"])

    def test_comma_and_space_and_slash(self):
        self.assertEqual(mod.split_modifiers("LT,59"), ["LT", "59"])
        self.assertEqual(mod.split_modifiers("LT 59"), ["LT", "59"])
        self.assertEqual(mod.split_modifiers("LT/59"), ["LT", "59"])

    def test_lowercase_is_upper(self):
        self.assertEqual(mod.split_modifiers("lt, 59"), ["LT", "59"])

    def test_blank(self):
        self.assertEqual(mod.split_modifiers(""), [])
        self.assertEqual(mod.split_modifiers("   "), [])

    def test_double_separator_does_not_make_empty_codes(self):
        self.assertEqual(mod.split_modifiers("LT,,59"), ["LT", "59"])


class ClassificationTests(unittest.TestCase):
    def test_em_codes(self):
        for code in ("99213", "99214", "99285", "99396"):
            self.assertTrue(mod.is_em_code(code), code)

    def test_non_em_codes(self):
        for code in ("27447", "71046", "93000"):
            self.assertFalse(mod.is_em_code(code), code)

    def test_add_on_codes(self):
        self.assertTrue(mod.is_add_on("96375"))
        self.assertTrue(mod.is_add_on("96361"))
        self.assertFalse(mod.is_add_on("27447"))

    def test_empty_code_is_not_em(self):
        self.assertFalse(mod.is_em_code(""))


if __name__ == "__main__":
    unittest.main()
