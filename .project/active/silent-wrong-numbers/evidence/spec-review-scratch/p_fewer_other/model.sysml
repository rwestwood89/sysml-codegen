package PF {
    private import ScalarValues::*;
    calc def Sub { in a : Real; in b : Real = 1.0; return r : Real = a - b; }
    part def Plant {
        attribute small : Real = 3.0;
        calc diff : Sub { in b = small; }
        attribute result : Real = diff.r;
    }
    part plant : Plant;
}
