"""The SDRAM settings reader must accept both literal and localparam overrides."""
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

SOURCE = (Path(__file__).parent / 'harness.py').read_text()
CONTROLLER = "module io_sdram #(\n parameter REFRESH_INTERVAL = 10'd736,\n parameter WR_DATA_LATCH = 0\n) (\n input clk\n);\nendmodule\n"
TOP = """localparam SDRAM_WRITE_PIPE =
`ifdef PIPE
 1;
`else
 0;
`endif
io_sdram #(.WR_DATA_LATCH(%s), .REFRESH_INTERVAL(10'd700)) isr0 (.clk(clk));
"""


@unittest.skipUnless(shutil.which('verilator'), 'verilator preprocessor unavailable')
class SdramParameterTests(unittest.TestCase):
    def read(self, value, defs=()):
        # harness.py imports the private OS tools, so load only this function.
        body = re.search(r'^def sdram_parameters.*?(?=^def rtl)', SOURCE, re.S | re.M).group(0)
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            target = root / 'src/fpga/targets/pocket'
            target.mkdir(parents=True)
            (target / 'io_sdram.v').write_text(CONTROLLER)
            (target / 'core_top.v').write_text(TOP % value)

            scope = dict(OS=root, re=re, subprocess=subprocess)
            exec(body, scope)
            return scope['sdram_parameters'](defs, root)

    def test_literal_and_localparam_values(self):
        self.assertEqual(self.read('1'), {'REFRESH_INTERVAL': 700, 'WR_DATA_LATCH': 1})
        self.assertEqual(self.read('SDRAM_WRITE_PIPE')['WR_DATA_LATCH'], 0)
        self.assertEqual(self.read('SDRAM_WRITE_PIPE', ['PIPE'])['WR_DATA_LATCH'], 1)

    def test_unknown_name_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unresolved'):
            self.read('MISSING_NAME')


if __name__ == '__main__':
    unittest.main()
