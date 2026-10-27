package U2 {
  private import ScalarValues::*; private import NumericalFunctions::*;
  part def Server { attribute power : Real default 10.0; }
  part def Rack { part servers : Server[2]; attribute total : Real = sum(servers.power); }
  part def Site { part racks : Rack[2]; attribute total : Real = sum(racks.total); }
  part site : Site {
    part rack_1 :> racks {
      part server_1 :> servers { :>> power = 15.0; }
    }
  }
}
