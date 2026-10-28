// Re-audit probe (must not over-refuse): the usage redefines member a and lists its own members. 1 + 20 = 21.
package c3 {
    private import ScalarValues::*;
    private import NumericalFunctions::sum;
    part def Server { attribute power : Real default 10.0; }
    part def Rack {
        part servers : Server[2];
        part a : Server :> servers { :>> power default 15.0; }
        part b : Server :> servers { :>> power default 20.0; }
        attribute total : Real = sum(servers.power);
    }
    part rack : Rack {
        part :>> servers = (a, b);
        part :>> a { :>> power = 1.0; }
    }
}
