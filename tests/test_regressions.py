#!/usr/bin/env python
# -*- coding: UTF-8 -*-
"""DSFF regression tests.

"""
import sqlite3
from pathlib import Path
from unittest.mock import patch

from .utils import *


DATA = [["hash", "a", "b", "label"], ["x", 1, 2.5, "upx"], ["y", 3, None, "?"]]
FEATURES = {'a': "feature A", 'b': "feature B"}


class TestRegressions(DsffTestCase):
    def test_metadata_values(self):
        # booleans, None and apostrophes in metadata shall not make the file unreadable
        with DSFF("test", 'w') as f:
            f.write(DATA, FEATURES, {'flag': True, 'none': None, 'note': "it's"})
        with DSFF("test.dsff", 'r+') as f:
            f['other'] = "isn't"
        self.assertEqual(DSFF("test.dsff").metadata, {'flag': True, 'none': None, 'note': "it's", 'other': "isn't"})

    def test_paths(self):
        # absolute paths shall be recognized by the is_* functions and DSFF.format
        with DSFF("test", 'w') as f:
            f.write(DATA, FEATURES)
            f.to_arff()
            f.to_db()
        for fmt in ["arff", "db", "dsff"]:
            path = os.path.abspath(f"test.{fmt}")
            self.assertTrue(globals()[f'is_{fmt}'](path))
            self.assertEqual(DSFF.format(path), fmt)
        self.assertIsNone(DSFF.format(b"PK\x03\x04\x14\x00\x00\x00\x08\x00P\xb3T\\F\xc7MH"))
        # a dot in the name shall not be taken for an extension
        with DSFF("test-v1.2", 'w') as f:
            f.write(DATA, FEATURES)
            f.to_csv()
        self.assertTrue(os.path.isfile("test-v1.2.csv"))
        # an input file with another extension shall be used as is
        with open("test.txt", 'w') as f:
            f.write("a;b\n1;2\n")
        with DSFF("test2", 'w') as f:
            f.from_csv("test.txt")
            self.assertEqual(f.data, [["a", "b"], [1, 2]])

    def test_rewrite(self):
        # rewriting smaller data or features shall not leave cells of the previous ones
        with DSFF("test", 'w') as f:
            f.write(DATA, FEATURES)
        with DSFF("test.dsff", 'r+') as f:
            f.write([["a"], [9]], {'a': "feature A"})
        f = DSFF("test.dsff")
        self.assertEqual(f.data, [["a"], [9]])
        self.assertEqual(f.features, {'a': "feature A"})

    def test_read_only(self):
        with DSFF("test", 'w') as f:
            f.write(DATA, FEATURES)
        with DSFF("test.dsff") as f:
            self.assertRaises(ValueError, f.write, [["z"], [0]])
            self.assertRaises(ValueError, f.__setitem__, "key", "value")
            self.assertRaises(ValueError, f.from_csv, "test.csv")

    def test_types(self):
        # only scalar literals are evaluated
        with DSFF("test", 'w') as f:
            f.write([["name", "label"], ["[1]", "1.5"], ["(1, 2)", "x"]])
            self.assertEqual(f.data, [["name", "label"], ["[1]", 1.5], ["(1, 2)", "x"]])

    def test_exception_in_context(self):
        with DSFF("test", 'w') as f:
            f.write(DATA, FEATURES)
        try:
            with DSFF("test.dsff", 'r+') as f:
                f['key'] = "value"
                raise RuntimeError
        except RuntimeError:
            pass
        self.assertNotIn("key", DSFF("test.dsff").metadata)

    def test_undefined_not_removed(self):
        with open("undefined.dsff", 'w') as f:
            f.write("keep")
        DSFF()
        self.assertTrue(os.path.isfile("undefined.dsff"))

    def test_all(self):
        import dsff
        self.assertNotIn("load_workbook", dsff.__all__)
        self.assertIn("is_dsff", dsff.__all__)

    def test_arff(self):
        # no label column
        with DSFF("test", 'w') as f:
            f.write([["a", "b"], [1, 2]], {'a': "A", 'b': "B"})
            self.assertNotIn("class", f.to_arff(text=True))
        # quotes and commas in values, missing value in the first row, nominal class
        with DSFF("test", 'w') as f:
            f.write([["name", "x", "label"], ["it's, ok", None, "upx"], ["a\\b", 2.5, "?"]], {'name': "N", 'x': "X"})
            arff = f.to_arff(text=True)
            f.to_arff()
        self.assertIn("@ATTRIBUTE x     NUMERIC", arff)
        self.assertIn("@ATTRIBUTE class {'upx'}", arff)
        self.assertEqual(load_arff("test.arff")['data'][1:], [["it's, ok", None, "upx"], ["a\\b", "2.5", None]])
        # standard ARFF files from Weka
        self.assertTrue(is_arff("% comment\n\n@RELATION iris\n@ATTRIBUTE 'petal width' REAL\n"
                                "@ATTRIBUTE class {Iris-setosa,Iris-virginica}\n\n@DATA\n0.2,Iris-setosa\n"))
        self.assertFalse(is_arff("@RELATION 'x'\n\n@ATTRIBUTE a NUMERIC\n"))
        # comments that are not feature descriptions
        with open("weka.arff", 'w') as f:
            f.write("% 1. Title: Iris\n@RELATION iris\n@ATTRIBUTE a REAL\n@ATTRIBUTE class {x}\n@DATA\n1,x\n% a: A\n")
        self.assertEqual(load_arff("weka.arff")['features'], {'a': "A"})

    def test_db(self):
        data = [["order", "file name", "label"], ["1", "x", "upx"], ["1", "y", "?"]]
        with DSFF("test", 'w') as f:
            f.write(data, {'order': "O"})
            f.to_db()
            f.to_db()  # overwrite
            sql = f.to_db(text=True)
        self.assertIn("INSERT INTO \"data\" VALUES(1,'y',NULL);", sql)
        conn = sqlite3.connect("test.db")
        self.assertEqual(conn.execute("SELECT * FROM data;").fetchall(), [(1, "x", "upx"), (1, "y", None)])
        conn.close()
        with DSFF("test", 'w') as f:
            f.write([["a", "label"]], {'a': "A"})
            self.assertIsNone(f.to_db())

    def test_pyarrow(self):
        if PYARROW:
            with DSFF("test", 'w') as f:
                f.write(DATA, FEATURES, {'m': 1})
                f.to_parquet()
            d = load_parquet("test.parquet")
            self.assertEqual(d['features'], FEATURES)
            self.assertEqual(d['metadata'], {'m': 1})
            self.assertEqual(d['data'][2], ["y", 3, None, None])

    def test_csv(self):
        with open("test.csv", 'w') as f:
            f.write("hash;a;label\nx;1;upx\n")
        self.assertEqual(load_csv("test.csv")['features'], {'a': ""})
        with DSFF("test", 'w') as f:
            f.from_csv("test.csv", exclude=())
            self.assertEqual(f.features, {'hash': "", 'a': ""})
    
    def test_edge_cases(self):
        # binary-like text is not a CSV
        self.assertFalse(is_csv("a;b\x00\n1;2\n"))
        # quoting errors and metadata comments in ARFF
        base = "@RELATION x\n@ATTRIBUTE a STRING\n@DATA\n"
        self.assertFalse(is_arff(base + "'unterminated\n"))
        self.assertFalse(is_arff(base + "'a' b\n"))
        self.assertEqual(load_arff_text(base + "% metadata: {'k': True}\n'a'\n")['metadata'], {'k': True})
        self.assertFalse(is_arff(base + "% metadata: {bad}\n'a'\n"))
        # metadata saved by older versions (Python representation) and unparsable metadata
        with DSFF("test", 'w') as f:
            f.write(DATA, FEATURES)
            f._DSFF__wb.properties.description = "{'k': True, 'note': \"it's\"}"
            self.assertEqual(f.metadata, {'k': True, 'note': "it's"})
            f._DSFF__wb.properties.description = "{bad"
            self.assertRaises(BadDsffFile, getattr, f, "metadata")
            f._DSFF__wb.properties.description = None
        # columns with mixed types are exported to Arrow formats as strings
        if PYARROW:
            with DSFF("test", 'w') as f:
                f.write([["a", "label"], [1, "x"], ["y", "x"]])
                self.assertEqual(f._to_table().column("a").to_pylist(), ["1", "y"])

    
    def test_input_types(self):
        # tuples and path-like objects are supported ; other types shall raise BadInputData
        with DSFF(Path("test"), 'w') as f:
            f.write((("a", "b"), (1, 2)))
            self.assertEqual(f.data, [["a", "b"], [1, 2]])
            f.to_csv(Path("out"))
            for args in [(5, ), (None, 5), (None, None, 5)]:
                self.assertRaises(BadInputData, f.write, *args)
        self.assertTrue(is_csv(Path("out.csv")))
        self.assertRaises(FileNotFoundError, is_csv, Path(BAD))
        # the extension can be omitted when reading
        self.assertEqual(DSFF("test", 'r').data, DSFF(Path("test.dsff")).data)
        # a trailing slash shall not lose the name of the dataset
        with DSFF("test") as f:
            f.to_dataset("ds")
        with DSFF() as f:
            f.write("ds/")
            self.assertEqual(f.path, "ds.dsff")
        # bytes are a content, not the name of a folder
        self.assertFalse(is_dataset(b"ds"))
    
    def test_home_folder(self):
        with patch.dict(os.environ, {'HOME': os.getcwd(), 'USERPROFILE': os.getcwd()}):
            with DSFF("~/test", 'w') as f:
                f.write(DATA, FEATURES)
                for fmt in (fmts := ["arff", "csv", "dataset", "db"] + (["parquet"] if PYARROW else [])):
                    getattr(f, f"to_{fmt}")(f"~/{fmt}")
            self.assertEqual(len(DSFF("~/test.dsff").data), 3)
            self.assertTrue(is_dataset("~/dataset"))
            for fmt in fmts:
                path = f"~/{fmt}" + (f".{fmt}" if fmt != "dataset" else "")
                self.assertEqual(len(globals()[f'load_{fmt}'](path)['data']), 3)
    
    def test_cell_values(self):
        values = ["=1+1", 2**53 + 1, 2**70, -2**70, "1_0", "12e3456", 1.5, True]
        with DSFF("test", 'w') as f:
            f.write([["a"]] + [[v] for v in values + [float("nan"), float("inf")]], {'a': "=A"})
        f = DSFF("test.dsff")
        self.assertEqual([r[0] for r in f.data[1:]], values + ["?", "inf"])
        # strings starting with '=' are not formulas
        self.assertEqual((f['data']["A2"].data_type, f['features']["B2"].data_type), ("s", "s"))
        with DSFF("test", 'w') as f:
            self.assertRaises(BadInputData, f.write, [["a"], ["x\x01"]])
            f.write([["a"], ["x" * 400]])
            self.assertEqual(f['data'].column_dimensions['A'].width, 255)
    
    def test_big_integers(self):
        data = [["a", "b"], [2**70, 1], [1, 2], [None, 3]]
        for fmt in ["db"] + (["feather", "orc", "parquet"] if PYARROW else []):
            with self.subTest(fmt=fmt):
                with DSFF("test", 'w') as f:
                    f.write(data)
                    getattr(f, f"to_{fmt}")()
                with DSFF("back", 'w') as f:
                    getattr(f, f"from_{fmt}")("test")
                    self.assertEqual(f.data, data[:3] + [["?", 3]])
    
    def test_arrow_no_value(self):
        for fmt in (["feather", "orc", "parquet"] if PYARROW else []):
            for rows in [[], [[None, 1]]]:
                with self.subTest(fmt=fmt, rows=rows):
                    with DSFF("test", 'w') as f:
                        f.write([["a", "b"]] + rows)
                        getattr(f, f"to_{fmt}")()
                    self.assertEqual(globals()[f'load_{fmt}'](f"test.{fmt}")['data'], [["a", "b"]] + rows)
    
    def test_arff_special_characters(self):
        value = "a\nb\\n\u2028'\u00e9"
        with DSFF("test", 'w') as f:
            f.write([["x<y"], [value]], {'x<y': "a\nb"})
            f.to_arff()
            self.assertTrue(is_arff(f.to_arff(text=True)))
        d = load_arff("test.arff")
        self.assertEqual(d['data'], [["x[lt]y"], [value]])
        self.assertEqual(d['features'], {'x[lt]y': "a b"})
        # escapes in names
        self.assertEqual(load_arff_text("@RELATION r\n@ATTRIBUTE 'it\\'s' REAL\n@DATA\n1.5\n")['data'][0], ["it's"])
    
    def test_document_properties(self):
        with DSFF("test", 'w') as f:
            f.write(DATA, FEATURES, {'version': 2})
            # a property that is not set shall not hide the metadata
            self.assertEqual(f['version'], 2)
            self.assertIsNone(f['category'])
            # names of attributes and methods of openpyxl's object shall not be overwritten
            f['to_tree'] = "x"
            f['created'] = datetime(2020, 1, 1)
            self.assertRaises(TypeError, f.__setitem__, "title", TEST_OBJECT)
        with DSFF("test.dsff", 'r+') as f:
            self.assertEqual((f['to_tree'], f['created']), ("x", datetime(2020, 1, 1)))
            self.assertEqual(f.metadata['created'], "2020-01-01T00:00:00")
            f.name = "renamed"
        self.assertEqual(DSFF("test.dsff").name, "renamed")
    
    def test_no_user_name(self):
        with patch("dsff.formats.getuser", side_effect=OSError):
            with DSFF("test", 'w') as f:
                f.write(DATA)
        self.assertEqual(DSFF("test.dsff").data[0], DATA[0])
    
    def test_bad_files(self):
        # a missing database shall not be created
        self.assertRaises(FileNotFoundError, load_db, "missing.db")
        self.assertFalse(os.path.exists("missing.db"))
        open("empty.csv", 'w').close()
        self.assertRaises(BadInputData, load_csv, "empty.csv")
        with open("blank.csv", 'w') as f:
            f.write("a;b\n\n1;2\n\n")
        self.assertEqual(load_csv("blank.csv")['data'], [["a", "b"], ["1", "2"]])


def load_arff_text(text):
    with open("text.arff", 'w') as f:
        f.write(text)
    return load_arff("text.arff")
