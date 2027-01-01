package Probe {
    private import ScalarValues::*;
    calc def Override { in x : Real default 3.0; out y : Real = x; y = x + 1.0; }
    part plant { calc test : Override; }
}
