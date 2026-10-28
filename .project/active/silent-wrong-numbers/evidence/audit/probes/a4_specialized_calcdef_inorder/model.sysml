// Audit probe: calc def specializing another, usage with in-order unprefixed inputs. Model means 7.
package a4 {
    private import ScalarValues::*;
    calc def Sub { in a : Real; in b : Real; return r : Real = a - b; }
    calc def Sub2 :> Sub;
    part def Plant {
        attribute big : Real = 10.0;
        attribute small : Real = 3.0;
        calc diff : Sub2 { in a = big; in b = small; }
        attribute result : Real = diff.r;
    }
    part plant : Plant;
}
