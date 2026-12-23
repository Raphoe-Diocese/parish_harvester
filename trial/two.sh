if [ "$1" = 1 ]; then python trial/run3.py; else python trial/xmas_look.py $(($1-1)) 2; fi
