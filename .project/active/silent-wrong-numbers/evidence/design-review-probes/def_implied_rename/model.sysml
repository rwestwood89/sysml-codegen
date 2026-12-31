package DIR {
    private import ScalarValues::*;
    calc def Sub { in a : Real; in b : Real; return r : Real = a - b; }
    calc def Sub3 :> Sub { in c : Real; }
    part def Plant {
        attribute one : Real = 1.0;
        attribute three : Real = 3.0;
        calc k : Sub3 { in c = one; in b = three; }
        attribute result : Real = k.r;
    }
    part plant : Plant;
}
