package PER {
    private import ScalarValues::*;
    calc def Sub { in a : Real; in b : Real; return r : Real = a - b; }
    part def Plant {
        attribute big : Real = 10.0;
        attribute small : Real = 3.0;
        calc diff : Sub { in y redefines b = small; in x redefines a = big; }
        attribute result : Real = diff.r;
    }
    part plant : Plant;
}
