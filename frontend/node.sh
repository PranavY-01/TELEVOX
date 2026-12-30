#!/bin/bash
set -eu
mkdir -p runtime/node
curl -fsSL https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz -o runtime/node.tar.xz
curl -fsSL https://nodejs.org/dist/v24.24.0/SHASUMS256.txt | grep ' node-v24.24.0-linux-x64.tar.xz$' | sed 's|node-v.*|runtime/node.tar.xz|' | sha256sum -c -
tar xf runtime/node.tar.xz -C runtime/node --strip-components=1
