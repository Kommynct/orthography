# Nixpkgs 26.05, immutable release and NAR hash from NixOS/nix flake.lock.
{ system ? builtins.currentSystem }:
let
  pkgs = import (builtins.fetchTarball {
    url = "https://releases.nixos.org/nixos/26.05/nixos-26.05.12658.1f607aa79b63/nixexprs.tar.zst";
    sha256 = "sha256-v+CWvNPgAsxoqWDWmkjhh3qwZiE/oGkhXT+QH79yg2o=";
  }) { inherit system; };
  python = pkgs.python313.withPackages (p: with p; [ numpy scipy torch scikit-image shapely pillow cairosvg cairocffi fonttools ]);
in pkgs.mkShell {
  packages = [ python pkgs.git pkgs.gh pkgs.fontconfig pkgs.coreutils pkgs.gnutar pkgs.cairo pkgs.age ];
  FONTCONFIG_FILE = pkgs.makeFontsConf { fontDirectories = [ pkgs.dejavu_fonts pkgs.liberation_ttf pkgs.noto-fonts ]; };
  PYTHONNOUSERSITE = "1";
  ORTHOGRAPHY_ENVIRONMENT = "nixpkgs-1f607aa79b6356ed45d3cd3c8079c196e79efa2c";
}
