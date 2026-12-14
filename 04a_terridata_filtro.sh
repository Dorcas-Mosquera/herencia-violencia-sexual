# Filtra de TerriData.txt (3,3 GB) solo los indicadores del estudio.
cd ~/mnt/feminista/Data
LC_ALL=C awk -F'|' 'NR==1 || $7 ~ /fecundidad espec[^|]*ica en mujeres de 10 a 14|nacidos vivos hijos de mujeres menores de 14|presunto delito sexual contra|ndice de pobreza multidimensional - IPM \(Censo\)|IPM - Jefatura del hogar femenina \(Censo\)|IPM - Centros poblados y rural disperso \(Censo\)|Tasa de violencia intrafamiliar en ni/' TerriData.txt > ~/mnt/feminista/ouputs/01_datos_procesados/_terridata_filtrado.txt
