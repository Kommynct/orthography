{
  description = "Private orthography research runtime";
  outputs = { self }: {
    devShells.x86_64-linux.default = import ./shell.nix { system = "x86_64-linux"; };
    nixosModules.worker = import ./nix/worker.nix;
  };
}
