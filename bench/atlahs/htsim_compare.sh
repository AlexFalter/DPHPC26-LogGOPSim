#!/usr/bin/env bash
# Builds htsim_ndp of upstream ATLAHS and of each commit of the fork, one new directory per version
# under $ATLAHS_FORK/versions, for htsim_compare.py. It touches nothing outside that directory and
# never replaces an existing build: a version that is already there with the same commit is kept.
#
# usage: bench/atlahs/htsim_compare.sh
#   ATLAHS_FORK  holds the clone of the fork in repo/   (default ~/lgs-bench/atlahs-fork)
#   LGS_REV      commit of this repository whose trace reader the fork versions use (default 294e689)
#
# Upstream is built as its own Makefiles build it (their flags, -std=c++11 -O3), the fork versions as
# the fork is built, with the adapter's integration/build.py (-O2 -g -std=c++23). Versions with a
# suffix are not commits: each changes one thing, to see one cause at a time. Every upstream build
# also prints, at the end, how many of the trace's operations completed (nothing else is changed).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
FORK="${ATLAHS_FORK:-$HOME/lgs-bench/atlahs-fork}"
VERSIONS="$FORK/versions"
LGS_REV="${LGS_REV:-294e689}"
UPSTREAM=fb51a99
# In the fork's order; each contains the ones before it.
FORK_COMMITS="5bae646 c4a4a3f 53bb414 ecb83d8 672b8eb f085639"

die() { echo "ERROR: $*" >&2; exit 1; }
[ -d "$FORK/repo/.git" ] || die "no clone of the fork in $FORK/repo"
# A repository on a Windows drive belongs to another user for WSL's git.
lgs_git() { git -c safe.directory="$ROOT" -C "$ROOT" "$@"; }
full() { git -C "$FORK/repo" rev-parse --verify "$1^{commit}"; }
previous=$(full $UPSTREAM)
for commit in $FORK_COMMITS; do
  git -C "$FORK/repo" merge-base --is-ancestor "$previous" "$(full "$commit")" \
    || die "$commit does not contain the commit before it: the list in this script is wrong"
  previous=$(full "$commit")
done
mkdir -p "$VERSIONS"
compiler="$(c++ --version | head -1)"

# True if $1 is a finished build of $2; fails on anything else that is in the way.
built() {
  [ -e "$1" ] || return 1
  [ -f "$1/build.txt" ] || die "$1 exists without build.txt (an interrupted build): use another ATLAHS_FORK or ask"
  grep -qx "$2" "$1/build.txt" || die "$1 was built from something else than '$2'"
  echo "have $(basename "$1")"
}

# --- the trace reader the fork's backend links against
lgs_full=$(lgs_git rev-parse --verify "$LGS_REV^{commit}")
LGS="$VERSIONS/lgs-src-$LGS_REV"
if ! built "$LGS" "lgs_commit $lgs_full"; then
  mkdir -p "$LGS/tree"
  lgs_git archive "$lgs_full" src config cmake tests | tar -x -C "$LGS/tree"
  cmake -S "$LGS/tree/src" -B "$LGS/build" -DCMAKE_BUILD_TYPE=RelWithDebInfo -DBUILD_TESTING=OFF \
    -DLOGGOPSIM_BUILD_BENCHMARKS=OFF -DLOGGOPSIM_GPU_SCAN=OFF -DCMAKE_DISABLE_FIND_PACKAGE_Clang=ON \
    > "$LGS/configure.log" 2>&1 || die "configure failed, see $LGS/configure.log"
  cmake --build "$LGS/build" --target trace_schema -j4 > "$LGS/build.log" 2>&1 \
    || die "build failed, see $LGS/build.log"
  printf 'lgs_commit %s\ncompiler %s\n' "$lgs_full" "$compiler" > "$LGS/build.txt"
fi

export_backend() { # commit directory
  # Upstream committed objects and programs next to the sources; none of them may be reused.
  git -C "$FORK/repo" archive "$1" sim/htsim-backend/sim \
    | tar -x -C "$2" --exclude='*.o' --exclude='*.a' --exclude='htsim_*' --exclude='parse_output'
}

record() { # directory name commit binary flags patch
  [ -x "$4" ] || die "$2: no $4 after the build"
  printf 'version %s\ncommit %s\nlgs_commit %s\ncompiler %s\nflags %s\npatch %s\nbinary %s\nsha256 %s\n' \
    "$2" "$3" "$(case "$2" in upstream*) echo none ;; *) echo "$lgs_full" ;; esac)" "$compiler" "$5" "$6" \
    "${4#"$1"/}" "$(sha256sum "$4" | cut -d' ' -f1)" > "$1/build.txt"
  echo "built $2"
}

# Replaces the line that is exactly $2 in file $1 by $3; fails unless it is there exactly once.
switch_line() {
  [ "$(grep -cxF "$2" "$1")" = 1 ] || die "'$2' is not in $1 exactly once"
  awk -v old="$2" -v new="$3" '$0 == old { print new; next } { print }' "$1" > "$1.new"
  cat "$1.new" > "$1"
  [ "$(grep -cxF "$3" "$1")" = 1 ] || die "replacing '$2' in $1 failed"
}
# ndp.h picks the NDP receiver's pull queue with #elifdef, a C++23 directive: older standards in strict
# mode skip it and get PrioPullQueue, C++23 takes it and gets FairPullQueue.
ELIFDEF='#elifdef FAIR_PULL_QUEUE'

# Counts completed operations: every one passes through MarkNodeAsDone once. Upstream prints a
# finishing time also when operations are left.
count_operations() { # sim directory
  local parser="$1/lgs/Parser.hpp" scheduler="$1/datacenter/logsim-interface.cpp"
  [ "$(grep -c 'void MarkNodeAsDone(uint32_t offset' "$parser")" = 2 ] || die "MarkNodeAsDone not found twice in $parser"
  [ "$(grep -c '^class SerializedGraph' "$parser")" = 1 ] || die "class SerializedGraph not found in $parser"
  [ "$(grep -c '^ *printf("PERFORMANCE: Processes' "$scheduler")" = 1 ] || die "final print not found in $scheduler"
  awk '/^class SerializedGraph/ { print "inline unsigned long &operations_done() { static unsigned long n = 0; return n; }" }
       { print }
       /void MarkNodeAsDone\(uint32_t offset/ { marking = 1 }
       marking && /\{/ { print "        ++operations_done();"; marking = 0 }' "$parser" > "$parser.new"
  cat "$parser.new" > "$parser"
  awk '/^ *printf\("PERFORMANCE: Processes/ {
         print "      { unsigned long total = 0; for (uint i = 0; i < p; ++i) total += parser.schedules[i].GetNumNodes();"
         print "        printf(\"OPERATIONS completed %lu of %lu\\n\", operations_done(), total); }" }
       { print }' "$scheduler" > "$scheduler.new"
  cat "$scheduler.new" > "$scheduler"
  [ "$(grep -c '++operations_done();' "$parser")" = 2 ] && [ "$(grep -c 'OPERATIONS completed' "$scheduler")" = 1 ] \
    || die "the operation count was not inserted"
}

# --- upstream and its variants
commit=$(full $UPSTREAM)
build_upstream() { # name define switch-the-queue(yes/no)
  local name=$1 define=$2 dir="$VERSIONS/$1" sim
  built "$dir" "commit $commit" && return 0
  mkdir -p "$dir/source"
  export_backend "$commit" "$dir/source"
  sim="$dir/source/sim/htsim-backend/sim"
  count_operations "$sim"
  if [ "$3" = yes ]; then switch_line "$sim/ndp.h" "$ELIFDEF" '#elif defined(FAIR_PULL_QUEUE)'; fi
  # The define goes with the compiler, so that the Makefiles' own CFLAGS stay as they are.
  { make -C "$sim" -j4 "CC=g++ $define" libhtsim.a \
      && make -C "$sim/datacenter" -j4 "CC=g++ $define" htsim_ndp; } > "$dir/build.log" 2>&1 \
    || die "$name: build failed, see $dir/build.log"
  local flags
  flags=$(grep -m1 -- '-c -o ndp\.o' "$dir/build.log" | sed 's/ -c -o ndp\.o.*//') || die "$name: no compile command of ndp.cpp"
  record "$dir" "$name" "$commit" "$sim/datacenter/htsim_ndp" "$flags" \
    "operation count${define:+; $define}$([ "$3" = yes ] && echo '; FairPullQueue')"
}
# Upstream's htsim is compiled without LIST_MATCH: messages are matched through a hash map, first
# posted first, and the check for unmatched messages at the end is compiled out. With it, upstream's
# own list matcher (lowest operation first) and that check are compiled in.
build_upstream upstream-make "" no
build_upstream upstream-make-fairpull "" yes
build_upstream upstream-make-list -DLIST_MATCH no
build_upstream upstream-make-list-fairpull -DLIST_MATCH yes

build_fork() { # name commit patch
  local name=$1 commit dir="$VERSIONS/$1"
  commit=$(full "$2")
  built "$dir" "commit $commit" && return 0
  mkdir -p "$dir/source"
  export_backend "$commit" "$dir/source"
  if [ "$3" = heap ] || [ "$3" = anyorder ]; then
    # 672b8eb changes two things that could matter: the order of equal times and the queue that
    # yields it. This variant keeps the order (aqcompare_func) and puts upstream's binary heap back.
    local file="$dir/source/sim/htsim-backend/sim/datacenter/logsim-interface.h"
    local old='    RadixActiveQueue<graph_node_properties> aq;'
    local new='    std::priority_queue<graph_node_properties,std::vector<graph_node_properties>,aqcompare_func> aq;'
    switch_line "$file" "$old" "$new"
    # With the order of equal times left to that heap, as before 672b8eb: the pair with 672b8eb-heap
    # differs in this one comparison only, not in the other corrections of 672b8eb.
    [ "$3" != anyorder ] || switch_line "$dir/source/sim/htsim-backend/sim/lgs/LogGOPSim.hpp" \
      '    if(x.time == y.time && x.ts > y.ts) return true;' '    // equal times: whatever order the heap yields'
  elif [ "$3" = priopull ]; then
    switch_line "$dir/source/sim/htsim-backend/sim/ndp.h" "$ELIFDEF" '#elif 0'
  fi
  PYTHONDONTWRITEBYTECODE=1 python3 "$LGS/tree/src/simulators/atlahs/integration/build.py" \
    --source "$dir/source" --output "$dir/build" --include "$LGS/tree/src" \
    --library "$LGS/build/libtrace_schema.a" --compiler c++ > "$dir/build.log" 2>&1 \
    || die "$name: build failed, see $dir/build.log"
  local patch=none
  [ "$3" != heap ] || patch='std::priority_queue instead of RadixActiveQueue'
  [ "$3" != anyorder ] || patch='std::priority_queue instead of RadixActiveQueue; equal times in heap order'
  [ "$3" != priopull ] || patch='PrioPullQueue'
  record "$dir" "$name" "$commit" "$dir/build/datacenter/htsim_ndp" "-O2 -g -std=c++23" "$patch"
}
for commit in $FORK_COMMITS; do build_fork "$commit" "$commit" none; done
build_fork 672b8eb-heap 672b8eb heap
build_fork 672b8eb-heap-anyorder 672b8eb anyorder
build_fork ecb83d8-priopull ecb83d8 priopull
build_fork 672b8eb-priopull 672b8eb priopull
echo "all versions in $VERSIONS"
