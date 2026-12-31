// Audit probe: s7 form with the list in the other order (b, a). Same members, so 35 (or a refusal), never 20.
package a6 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part def Rack {
        part servers : Server[2];
        attribute total : Real = sum(servers.power);
    }
    part rack : Rack {
        part :>> servers = (b, a);
        part a : Server :> servers { :>> power = 15.0; }
        part b : Server :> servers { :>> power = 20.0; }
    }
}
