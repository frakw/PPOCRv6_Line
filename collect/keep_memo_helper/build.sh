#!/bin/bash
# Builds keep.dex, the three small programs that run on the Android itself (see ../keep_memo.py).
#   build.sh <d8.jar or r8.jar of the Android build tools>
# The folder stubs/ holds outlines of the few classes of Android the programs use, to compile
# against; on the device the real ones are used. Needs a JDK (javac) only.
set -e
cd "$(dirname "$0")"
rm -rf build && mkdir -p build/stubs build/classes
javac -nowarn -source 8 -target 8 -d build/stubs $(find stubs -name '*.java')
javac -nowarn -source 8 -target 8 -cp build/stubs -d build/classes $(find src -name '*.java')
java -cp "${1:?the d8 or r8 jar}" com.android.tools.r8.D8 --min-api 26 --no-desugaring --output build $(find build/classes -name '*.class')
mv build/classes.dex keep.dex && rm -rf build && ls -l keep.dex
