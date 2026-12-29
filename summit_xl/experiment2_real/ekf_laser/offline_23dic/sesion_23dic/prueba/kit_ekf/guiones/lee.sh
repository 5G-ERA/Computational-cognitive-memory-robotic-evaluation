#!/bin/bash
# lee.sh de PEGA (el de verdad es del kit del filtro). SONDA_ESCENA = bien | km | deriva | sindato
R="ruedas x +0.000 y +0.000 rumbo +0.0 (n 250) · laser x +0.010 y -0.002 rumbo +0.3 (n 20) · amcl x -0.020 y +0.010 rumbo +0.5"
case "${SONDA_ESCENA:-bien}:$1" in
  bien:sonda1)   echo "$1 · 12:00:01 · filtro x +0.012 y -0.003 rumbo +0.4 (n 75) · $R";;
  bien:*)        echo "$1 · 12:00:06 · filtro x +0.013 y -0.003 rumbo +0.4 (n 75) · $R";;
  km:sonda1)     echo "$1 · 12:00:01 · filtro x +8264.100 y +27690.300 rumbo +36.0 (n 75) · $R";;
  km:*)          echo "$1 · 12:00:06 · filtro x +9762.400 y +27811.900 rumbo +36.2 (n 75) · $R";;
  deriva:sonda1) echo "$1 · 12:00:01 · filtro x +1.850 y +2.510 rumbo +174.6 (n 75) · $R";;
  deriva:*)      echo "$1 · 12:00:06 · filtro x +2.960 y +2.400 rumbo +174.9 (n 75) · $R";;
  sindato:*)     echo "$1 · 12:00:01 · filtro SIN DATO · ruedas x +0.000 y +0.000 rumbo +0.0 (n 250) · laser SIN DATO · amcl SIN TF";;
esac
