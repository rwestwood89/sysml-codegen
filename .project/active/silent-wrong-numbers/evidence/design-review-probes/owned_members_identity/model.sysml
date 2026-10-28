package ov {
    private import ScalarValues::*;
    calc def Twice { in v : Real; return r : Real = 2.0 * v; }
    calc def Bare { in a : Real; a * 2.0 }
    constraint def K { in x : Real; x < 5.0 }
    part def Site {
        attribute x : Real = 1.0;
        calc m : Twice { in v = x; v * 3.0 }
        constraint k : K { in x = x; }
        constraint k2 { in y : Real = x; y < 3.0 }
    }
    part site : Site;
}
