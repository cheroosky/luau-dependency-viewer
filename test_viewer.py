import tempfile
import unittest
from pathlib import Path

from viewer import cycles, module, requires, resolve, scan


class Viewer(unittest.TestCase):
    def test_example(self):
        graph = scan(Path(__file__).parent / "example")
        self.assertEqual(len(graph["edges"]["Main.client.luau"]), 2)
        self.assertFalse(graph["unresolved"])

    def test_ignore(self):
        self.assertEqual(
            list(
                requires(
                    '-- require(X)\n[=[require(A)]=] "require(B)" require(script.Parent.Foo)'
                )
            ),
            ["script.Parent.Foo"],
        )

    def test_init(self):
        self.assertEqual(module("Foo/init.lua"), "Foo")
        self.assertEqual(resolve("Foo", "script.Bar"), "Foo/Bar")

    def test_cycle(self):
        self.assertEqual(cycles({"a": ["b"], "b": ["a"]}), [["a", "b", "a"]])

    def test_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "A.lua").write_text("require(variable)")
            self.assertEqual(scan(Path(d))["unresolved"], [["A.lua", "variable"]])

    def test_relative(self):
        self.assertEqual(resolve("Lib/A", '"../B"'), "B")
