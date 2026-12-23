from verilog_agent.extract import extract_verilog, module_name


def test_extracts_fenced_verilog():
    text = """Here you go:
```verilog
module TopModule(output y);
  assign y = 1'b0;
endmodule
```
"""
    hdl = extract_verilog(text, expected_module="TopModule")
    assert hdl is not None
    assert "assign y = 1'b0;" in hdl
    assert module_name(hdl) == "TopModule"


def test_extracts_unfenced_module():
    text = "module Foo(input a, output b); assign b = a; endmodule"
    hdl = extract_verilog(text)
    assert hdl is not None
    assert module_name(hdl) == "Foo"


def test_prefers_expected_module_name():
    text = """
```verilog
module Other(output y); assign y = 1'b1; endmodule
```
```verilog
module TopModule(output y); assign y = 1'b0; endmodule
```
"""
    hdl = extract_verilog(text, expected_module="TopModule")
    assert hdl is not None
    assert module_name(hdl) == "TopModule"


def test_returns_none_when_missing():
    assert extract_verilog("no hardware here") is None


def test_keeps_truncated_module_without_endmodule():
    text = "```verilog\nmodule TopModule(output y);\n  assign y = 1'b0;\n"
    hdl = extract_verilog(text, expected_module="TopModule")
    assert hdl is not None
    assert "module TopModule" in hdl

