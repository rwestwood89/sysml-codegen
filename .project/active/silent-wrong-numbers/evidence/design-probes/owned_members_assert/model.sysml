package ov {
    private import ScalarValues::*;
    calc def Twice { in v : Real; return r : Real = 2.0 * v; }
    part def Site {
        attribute w : Real = 1.0;
        assert constraint k2 { in y : Real = w; y < 3.0 }
    }
    part site : Site;
}
