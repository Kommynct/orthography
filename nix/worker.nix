{ config, lib, pkgs, ... }:
let cfg = config.services.orthography-worker;
in {
  options.services.orthography-worker = {
    enable = lib.mkEnableOption "dedicated trusted orthography worker";
    user = lib.mkOption { type = lib.types.str; description = "Dedicated unprivileged user with access only to the private research repo."; };
    checkout = lib.mkOption { type = lib.types.str; description = "Absolute path of a dedicated clean Git checkout."; };
    interval = lib.mkOption { type = lib.types.str; default = "*:0/15"; description = "systemd OnCalendar expression; no catch-up runs."; };
    checkpointMirror = lib.mkOption { type = lib.types.nullOr lib.types.str; default = null; description = "Optional separate durable checkpoint disk directory."; };
  };
  config = lib.mkIf cfg.enable {
    assertions = [{ assertion = lib.hasPrefix "/" cfg.checkout; message = "orthography worker needs an absolute checkout path"; }];
    systemd.services.orthography-worker = {
      description = "Execute one new committed orthography request";
      serviceConfig = {
        Type = "oneshot";
        User = cfg.user;
        WorkingDirectory = cfg.checkout;
        ExecStart = "${pkgs.nix}/bin/nix develop --no-write-lock-file --command python ci/worker.py";
        NoNewPrivileges = true;
        PrivateTmp = true;
        ProtectSystem = "full";
        UMask = "0077";
      };
      environment = lib.optionalAttrs (cfg.checkpointMirror != null) { ORTHOGRAPHY_CHECKPOINT_MIRROR_ROOT = cfg.checkpointMirror; };
    };
    systemd.timers.orthography-worker = {
      wantedBy = [ "timers.target" ];
      timerConfig = { OnCalendar = cfg.interval; Persistent = false; Unit = "orthography-worker.service"; };
    };
  };
}
