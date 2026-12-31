{ pkgs
, ...
}:
{
  packages = builtins.attrValues
    {
      inherit (pkgs) verilator;
    };
  # https://devenv.sh/languages/
  languages.python = {
    enable = true;
    poetry = {
      enable = true;
      activate.enable = true;
    };
  };

  git-hooks.hooks = {
    nixpkgs-fmt.enable = true;
    pyright.enable = true;
    ruff-format.enable = true;
  };
}
