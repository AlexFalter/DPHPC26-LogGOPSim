#!/bin/sh
# Installs the build tools the student cluster lacks (gengetopt, re2c, Graphviz and pytest) into
# ~/loggopsim-env, a conda-forge environment made with micromamba. Does nothing once they exist.
set -eu
environment="$HOME/loggopsim-env"
for tool in gengetopt re2c dot pytest; do
    [ -x "$environment/bin/$tool" ] || missing=yes
done
[ -z "${missing:-}" ] && exit 0

micromamba="$HOME/.local/bin/micromamba"
if [ ! -x "$micromamba" ]; then
    mkdir -p "$HOME/.local"
    curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C "$HOME/.local" bin/micromamba
fi
# Recreated whole, so that an interrupted installation does not leave a broken environment.
rm -rf "${environment:?}"
"$micromamba" create --yes --quiet --prefix "$environment" --channel conda-forge \
    gengetopt 're2c>=4' graphviz pytest python
