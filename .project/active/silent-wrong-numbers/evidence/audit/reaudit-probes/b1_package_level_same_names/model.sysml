// Re-audit probe: package-level parts named a and b beside the rack's own members a and b. The bare names in rack's list resolve to rack's own members (inner scope first), so 15 + 20 = 35, or a refusal; never 100 + 200.
package b1 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part a : Server { :>> power = 100.0; }
    part b : Server { :>> power = 200.0; }
    part def Rack { part servers : Server[2]; attribute total : Real = sum(servers.power); }
    part rack : Rack {
        part :>> servers = (a, b);
        part a : Server :> servers { :>> power = 15.0; }
        part b : Server :> servers { :>> power = 20.0; }
    }
}
