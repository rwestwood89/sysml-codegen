// Re-audit B2 variant: the listed bare names resolve to rack2's members, not rack1's own. Expected: refused.
package b3 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part def Rack {
        part servers : Server[2];
        part a : Server :> servers { :>> power default 15.0; }
        part b : Server :> servers { :>> power default 20.0; }
        attribute total : Real = sum(servers.power);
    }
    part rack2 : Rack {
        part :>> a { :>> power = 60.0; }
        part :>> b { :>> power = 50.0; }
    }


    part def Rack1 :> Rack { alias ra for rack2::a; alias rb for rack2::b; part :>> servers = (ra, rb); }
    part rack1 : Rack1;
}
