// Audit probe: reversed order but every input names its formal with :>>. Model means r = big - small = 7.
package a3 {
    private import ScalarValues::*;
    calc def Sub { in a : Real; in b : Real; return r : Real = a - b; }
    part def Plant {
        attribute big : Real = 10.0;
        attribute small : Real = 3.0;
        calc diff : Sub { in :>> b = small; in :>> a = big; }
        attribute result : Real = diff.r;
    }
    part plant : Plant;
}
