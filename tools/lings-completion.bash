# Bash Tab-completion for the clickhouse-lings `lings` command.
_lings_complete() {
    local cur prev root ids
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
    root="$(dirname "$(readlink -f "$(command -v lings)")")"
    if [[ $COMP_CWORD -eq 1 ]]; then
        COMPREPLY=($(compgen -W "list next show check hint reset mock client local cloud setup status up down" -- "$cur"))
        return
    fi
    case "${COMP_WORDS[1]}" in
        show|check|hint|reset)
            if [[ $COMP_CWORD -eq 2 ]]; then
                ids=$(ls "$root/exercises" 2>/dev/null | cut -d- -f1)
                COMPREPLY=($(compgen -W "$ids" -- "$cur"))
            fi ;;
        mock)
            if [[ $COMP_CWORD -eq 2 ]]; then
                COMPREPLY=($(compgen -W "start status show reset finish abandon" -- "$cur"))
            fi ;;
        cloud)
            if [[ $COMP_CWORD -eq 2 ]]; then
                COMPREPLY=($(compgen -W "login on off logout status" -- "$cur"))
            fi ;;
        client)
            if [[ $COMP_CWORD -eq 2 ]]; then
                ids=$(ls "$root/exercises" 2>/dev/null | cut -d- -f1 | sed 's/^/ex/')
                COMPREPLY=($(compgen -W "$ids lings_data" -- "$cur"))
            fi ;;
    esac
}
complete -F _lings_complete lings
