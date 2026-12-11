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

    # Hermes' own Python reaches the network: `hermes pm repair` fetches a standalone
    # interpreter and `hermes plugins install` clones and resolves wheels. OpenSSL in a
    # uv-managed CPython looks for its CA bundle in the nix store, and this host sets
    # neither SSL_CERT_FILE nor NIX_SSL_CERT_FILE -- not even in a login shell. Without
    # this `make install` printed "python: install failed: CERTIFICATE_VERIFY_FAILED",
    # left every plugin dependency uninstalled, and still exited 0.
    #
    # The host bundle rather than nixpkgs' cacert, for the reason the header gives for
    # the driver and docker: it has to match what this machine trusts.
    export SSL_CERT_FILE=''${SSL_CERT_FILE:-/etc/ssl/certs/ca-certificates.crt}

    # PyPI wheels are manylinux binaries that dlopen a libstdc++ the loader cannot
    # find on NixOS: torch in effort/.venv dies with
    # "libstdc++.so.6: cannot open shared object file" without this.
    #
    # Exported for the one target that needs it (make qwen-laya) rather than set as
    # LD_LIBRARY_PATH here, which would hand these libraries to every nix binary in
    # the shell as well -- they carry their own RPATH and do not want them.
    export TRISMEGISTOS_WHEEL_LIBS="${pkgs.lib.makeLibraryPath [ pkgs.stdenv.cc.cc.lib pkgs.zlib ]}:/run/opengl-driver/lib"

    # Same bargain, for the desktop app. `hermes desktop` builds with electron-builder,
    # which downloads a prebuilt Electron: a generic FHS binary that finds none of its
    # 26 GTK/NSS/X11 libraries here and dies on libnspr4.so. nix-ld resolves the
    # interpreter -- which is why the error names a library and not the loader -- but
    # programs.nix-ld.libraries carries no GUI stack.
    #
    # Giving it these rather than running the app under nixpkgs' own electron keeps the
    # version the app was built against (40.10.2; nixpkgs has 41.10.3). Exported for
    # `make desktop` only, for the reason above: every nix binary hermes spawns would
    # otherwise inherit them.
    export TRISMEGISTOS_ELECTRON_LIBS="${pkgs.lib.makeLibraryPath (with pkgs; [
      glib nspr nss dbus.lib atk at-spi2-atk at-spi2-core cups.lib cairo gtk3 pango
      gdk-pixbuf expat libxkbcommon alsa-lib libdrm libgbm mesa systemd
      libx11 libxcomposite libxdamage libxext libxfixes libxrandr libxcb libxcursor
      libxi libxrender libxshmfence
      # ANGLE dlopens libEGL.so.1 / libGLESv2 at RUNTIME, so ldd never names them and
      # the binary links fine and then dies initialising a display. They come from
      # libglvnd; vulkan-loader is the same story for the Vulkan backend. Both sit in
      # nixpkgs' own electron RPATH, which is how they were found.
      libglvnd vulkan-loader
    ])}:/run/opengl-driver/lib"

    # GTK wants compiled GSettings schemas and this host publishes none on
    # XDG_DATA_DIRS, so Electron logs `g_settings_schema_source_lookup: assertion
    # 'source != NULL' failed` and any dialog that reads a setting is one assertion
    # away from taking the window with it. Same export-for-one-target bargain.
    export TRISMEGISTOS_ELECTRON_SCHEMAS="${pkgs.gsettings-desktop-schemas}/share/gsettings-schemas/${pkgs.gsettings-desktop-schemas.name}/glib-2.0/schemas"
  '';
}
