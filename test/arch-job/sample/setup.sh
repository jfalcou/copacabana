[ $# -eq 0 ] || return 1
[ "${0##*/}" != setup.sh ] || return 1
export SAMPLE_SETUP=1
