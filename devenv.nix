{ lib
, multiverse
, ...
}:
let
  # The version of the CI: pyproject.toml is the only place which has it
  ruffVersion = (lib.importTOML ./pyproject.toml).tool.poetry.group.dev.dependencies.ruff;
  ruff = multiverse.ruff.${ruffVersion};
in
{
  packages = [
    multiverse.verilator."5.050"
    ruff
  ];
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
    # ruff-format takes the package of this hook, which itself isn't enabled
    ruff.package = ruff;
  };
}
