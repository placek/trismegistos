# Developer shell for trismegistos. `.envrc` loads it through direnv.
#
# What is here: the tools the Makefile, scripts/ and effort/ actually invoke.
#
# What is deliberately NOT here, because NixOS provides it system-wide and a
# nix-shell copy would shadow something that has to match the host:
#
#   - the Nvidia driver and nvidia-smi, which must match the kernel module;
#   - docker and nvidia-container-toolkit, which run the llama.cpp image
#     (the Makefile header says the same);
#   - systemd, for the --user units `make enable` installs.
#
# Also not here: torch and laya. The effort shim's auto mode needs them, and
# they belong in the throwaway effort/.venv that `make qwen-laya` builds, not
# in a shell every command in this repo inherits.
{ pkgs ? import <nixpkgs> { } }:

pkgs.mkShell {
  name = "trismegistos";

  packages = with pkgs; [
    gnumake # the build is the Makefile
    git

    uv # `make test`, and Hermes' own venv in `make bump`
    python3 # scripts/, plugins/, effort/server.py
    nodejs # npm, for the pinned graft and defuddle under $(PREFIX)/tools

    curl # `make check`, `make status`, effort/verify.sh
    jq # poking llama.cpp's API by hand; verify.sh parses with python3
    ripgrep # graft's search, and the .ignore at the repo root is for it

    # `hf` and `huggingface-cli`, for the spike's GGUF downloads.
    python3Packages.huggingface-hub
    aria2 # hf's accelerated transfer, worth having for a 12 GB file
  ];

  shellHook = ''
    export MODELS=''${MODELS:-/srv/data/models}
    # HF_HOME is deliberately NOT exported here. It used to be, and the Makefile's
    # `HF_HOME ?=` could never win against an environment variable, so the effort
    # unit baked this shell's value while the Makefile documented another -- and
    # Laya's checkpoints ended up downloaded into both caches. The Makefile owns it.

    # PyPI wheels are manylinux binaries that dlopen a libstdc++ the loader cannot
    # find on NixOS: torch in effort/.venv dies with
    # "libstdc++.so.6: cannot open shared object file" without this.
    #
    # Exported for the one target that needs it (make qwen-laya) rather than set as
    # LD_LIBRARY_PATH here, which would hand these libraries to every nix binary in
    # the shell as well -- they carry their own RPATH and do not want them.
    export TRISMEGISTOS_WHEEL_LIBS="${pkgs.lib.makeLibraryPath [ pkgs.stdenv.cc.cc.lib pkgs.zlib ]}:/run/opengl-driver/lib"
  '';
}
