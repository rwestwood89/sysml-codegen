package IF {
    private import ScalarValues::*;
    calc def Sub { in a : Real; in b : Real; return r : Real = a - b; }
    calc def Sub2 :> Sub;
    calc def Sub3 :> Sub { in c : Real; }
    part def Plant {
        attribute big : Real = 10.0;
        attribute small : Real = 3.0;
        calc k1_inorder : Sub { in a = big; in b = small; }
        calc k2_reversed : Sub { in b = small; in a = big; }
        calc k3_typed_unprefixed : Sub { in b : Real = small; in a : Real = big; }
        calc k4_spec_reversed : Sub2 { in b = small; in a = big; }
        calc k5_spec3_third : Sub3 { in a = big; in b = small; in c = 1.0; }
        calc k6_spec3_named_c_first : Sub3 { in c = 1.0; in a = big; in b = small; }
        calc k7_fewer_match : Sub { in a = big; }
        calc k8_mixed_explicit_then_unprefixed : Sub { in :>> b = small; in a = big; }
        calc k9_redefines : Sub { in y redefines b = small; in x redefines a = big; }
        calc k10_shorthand : Sub { in :>> a = big; in :>> b = small; }
        calc k11_base : Sub;
    }
    part def Plant2 :> Plant {
        calc :>> k11_base { in b = 5.0; in a = 1.0; }
    }
}
