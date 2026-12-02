# Referencia de nodos — AGENCIAS · cómo ubicarlos en el SVG

Cómo leer `CARGA_LOGROS_BI (1).svg` para encontrar un nodo por su número.

## La regla

KNIME escribe **una sola etiqueta** debajo de cada nodo:

- Si el nodo **tiene anotación**, muestra la anotación → el número **no aparece**.
- Si **no tiene**, muestra `Node <id>`.

De los **154 nodos de AGENCIAS**, **126 se ven como `Node <id>`** y **28 llevan anotación propia**.
Esos 28 son los que no vas a encontrar buscando el número.

> El caso que te topaste: el metanodo **#106** se ve en el SVG como **`Cambiar fecha medicion`**.
> Buscar "106" o "FECHAS" no lo encuentra.

Ojo también: la anotación **no es única**. `Salesforce gestiones` aparece en #61 y #385,
`Pasivos` en #185 y #186, `Seguros` en #215 y #219. Para desambiguar, usa la posición: el SVG
ordena las sub-ramas de arriba abajo (Seguros arriba, TC Adicional abajo).

---

## Los 28 nodos con anotación

| Nodo | Tipo | Etiqueta en el SVG | Fase |
|---|---|---|---|
| **#1** | File Reader | **BASE PRODUCTIVIDAD LEYDI** | Fase 1 — base y fechas |
| **#24** | String Manipulation | **TC** | Fase 7 — Tarjetas de Crédito |
| **#28** | CSV Reader | **SF - Product2** | Fase 7 — Tarjetas de Crédito |
| **#36** | Joiner | **TC** | Fase 7 — Tarjetas de Crédito |
| **#61** | File Reader | **Salesforce gestiones** | Fase 1 — base y fechas |
| **#106** | FECHAS | **Cambiar fecha medicion** | Fase 1 — base y fechas |
| **#107** | Excel Reader | **Familia Productos** | Fase 3 — filtros de rama y familia |
| **#110** | String Manipulation | **quita espacio** | Fase 1 — base y fechas |
| **#139** | CSV Reader | **ENTREGAS SF** | Fase 7 — Tarjetas de Crédito |
| **#154** | Rule-based Row Filter | **TC ADICIONAL** | Fase 7 — Tarjetas de Crédito |
| **#156** | String Manipulation | **ADICIONAL** | Fase 7 — Tarjetas de Crédito |
| **#159** | Joiner | **ADICIONAL** | Fase 7 — Tarjetas de Crédito |
| **#171** | Joiner | **DAU** | Fase 6 — Financiamientos y Débitos |
| **#172** | Rule-based Row Filter | **Financiamientos** | Fase 6 — Financiamientos y Débitos |
| **#174** | Joiner | **FINANCIAMIENTOS** | Fase 6 — Financiamientos y Débitos |
| **#185** | Rule-based Row Filter | **Pasivos** | Fase 5 — Préstamos y Certif/Cuentas |
| **#186** | Joiner | **Pasivos** | Fase 5 — Préstamos y Certif/Cuentas |
| **#191** | Joiner | **Préstamos** | Fase 5 — Préstamos y Certif/Cuentas |
| **#198** | Rule-based Row Filter | **Préstamos** | Fase 5 — Préstamos y Certif/Cuentas |
| **#202** | Rule-based Row Filter | **Pensiones** | Fase 4 — Seguros y Fondos de Pensión |
| **#208** | Joiner | **Pensiones** | Fase 4 — Seguros y Fondos de Pensión |
| **#215** | Rule-based Row Filter | **Seguros** | Fase 4 — Seguros y Fondos de Pensión |
| **#219** | Joiner | **Seguros** | Fase 4 — Seguros y Fondos de Pensión |
| **#226** | File Reader | **Usuarios** | Fase 8 — cola y salida |
| **#385** | File Reader | **Salesforce gestiones** | Fase 1 — base y fechas |
| **#389** | Rule Engine | **Etapa de Gestion** | Fase 1 — base y fechas |
| **#426** | Excel Reader | **Gerente de Agencias** | Fase 2 — maestro y jefe de agencia |
| **#427** | Excel Reader | **Peso Puestos** | Fase 2 — maestro y jefe de agencia |

---

## Los 126 restantes

Se ven como `Node <id>`, así que el número del documento es literalmente lo que aparece en el
dibujo. Ejemplo: el nodo **#112** (punto de bifurcación) se ve como `Node 112`.

---

## Nodos internos de metanodos

Los que en la documentación llevan **dos** almohadillas (`##27`, `##233`) están **dentro** de un
metanodo: no se ven en el lienzo principal. Hay que abrir el metanodo para verlos.

| Metanodo | Etiqueta en el SVG | Nodos internos |
|---|---|---|
| **#106** `FECHAS` | `Cambiar fecha medicion` | `Mes Anterior #32` y 3 `Constant Value Column` (`##99` `FECHA_FIN`, `##100` `FECHA_CORTE`, `##101` `FECHA_INICIO`) |
| **#32** `Mes Anterior` (dentro de #106) | — | `##23` parámetro de fecha · `##29` shift −9 días · `##27` fuerza día 31 · `##34` shift 0 meses · `##33` fuerza día 01 |
| **#236** `Filtros Temp` | `Node 236` | `##233` filtro de puesto · `##234` `COD_EMPLEADO` vacío · `##235` filtro de producto |

---

## Tabla completa

| Nodo | Tipo | Etiqueta en el SVG | Fase |
|---|---|---|---|
| #1 | File Reader | **BASE PRODUCTIVIDAD LEYDI** | Fase 1 — base y fechas |
| #6 | Joiner | Node 6 | Fase 3 — filtros de rama y familia |
| #16 | String Manipulation | Node 16 | Fase 3 — filtros de rama y familia |
| #17 | String Manipulation | Node 17 | Fase 3 — filtros de rama y familia |
| #18 | String Manipulation | Node 18 | Fase 3 — filtros de rama y familia |
| #19 | String Manipulation | Node 19 | Fase 3 — filtros de rama y familia |
| #20 | String Manipulation | Node 20 | Fase 3 — filtros de rama y familia |
| #21 | String Manipulation | Node 21 | Fase 3 — filtros de rama y familia |
| #23 | Rule-based Row Filter | Node 23 | Fase 7 — Tarjetas de Crédito |
| #24 | String Manipulation | **TC** | Fase 7 — Tarjetas de Crédito |
| #28 | CSV Reader | **SF - Product2** | Fase 7 — Tarjetas de Crédito |
| #36 | Joiner | **TC** | Fase 7 — Tarjetas de Crédito |
| #38 | String Manipulation | Node 38 | Fase 7 — Tarjetas de Crédito |
| #39 | Rule-based Row Filter | Node 39 | Fase 7 — Tarjetas de Crédito |
| #60 | String Manipulation | Node 60 | Fase 1 — base y fechas |
| #61 | File Reader | **Salesforce gestiones** | Fase 1 — base y fechas |
| #65 | String Manipulation | Node 65 | Fase 1 — base y fechas |
| #68 | Rule-based Row Filter | Node 68 | Fase 6 — Financiamientos y Débitos |
| #84 | Rule Engine | Node 84 | Fase 1 — base y fechas |
| #86 | String Cleaner | Node 86 | Fase 1 — base y fechas |
| #87 | String to Number | Node 87 | Fase 1 — base y fechas |
| #95 | Joiner | Node 95 | Fase 2 — maestro y jefe de agencia |
| #96 | Column Renamer | Node 96 | Fase 2 — maestro y jefe de agencia |
| #97 | Column Filter | Node 97 | Fase 2 — maestro y jefe de agencia |
| #106 | FECHAS | **Cambiar fecha medicion** | Fase 1 — base y fechas |
| #107 | Excel Reader | **Familia Productos** | Fase 3 — filtros de rama y familia |
| #108 | Rule-based Row Filter | Node 108 | Fase 1 — base y fechas |
| #109 | String Manipulation | Node 109 | Fase 3 — filtros de rama y familia |
| #110 | String Manipulation | **quita espacio** | Fase 1 — base y fechas |
| #111 | Rule Engine | Node 111 | Fase 3 — filtros de rama y familia |
| #112 | Rule Engine | Node 112 | Fase 3 — filtros de rama y familia |
| #139 | CSV Reader | **ENTREGAS SF** | Fase 7 — Tarjetas de Crédito |
| #140 | String Manipulation | Node 140 | Fase 7 — Tarjetas de Crédito |
| #141 | Joiner | Node 141 | Fase 7 — Tarjetas de Crédito |
| #142 | Rule-based Row Filter | Node 142 | Fase 7 — Tarjetas de Crédito |
| #143 | Rule-based Row Filter | Node 143 | Fase 7 — Tarjetas de Crédito |
| #144 | Column Filter | Node 144 | Fase 7 — Tarjetas de Crédito |
| #145 | Column Renamer | Node 145 | Fase 7 — Tarjetas de Crédito |
| #146 | Rule Engine | Node 146 | Fase 1 — base y fechas |
| #147 | Rule Engine | Node 147 | Fase 1 — base y fechas |
| #148 | Rule Engine | Node 148 | Fase 1 — base y fechas |
| #149 | Rule Engine | Node 149 | Fase 1 — base y fechas |
| #150 | Rule Engine | Node 150 | Fase 1 — base y fechas |
| #151 | Rule Engine | Node 151 | Fase 7 — Tarjetas de Crédito |
| #152 | Column Resorter | Node 152 | Fase 7 — Tarjetas de Crédito |
| #153 | Column Filter | Node 153 | Fase 7 — Tarjetas de Crédito |
| #154 | Rule-based Row Filter | **TC ADICIONAL** | Fase 7 — Tarjetas de Crédito |
| #155 | Column Filter | Node 155 | Fase 7 — Tarjetas de Crédito |
| #156 | String Manipulation | **ADICIONAL** | Fase 7 — Tarjetas de Crédito |
| #157 | Rule-based Row Filter | Node 157 | Fase 7 — Tarjetas de Crédito |
| #158 | Column Renamer | Node 158 | Fase 7 — Tarjetas de Crédito |
| #159 | Joiner | **ADICIONAL** | Fase 7 — Tarjetas de Crédito |
| #160 | Column Filter | Node 160 | Fase 7 — Tarjetas de Crédito |
| #161 | Joiner | Node 161 | Fase 7 — Tarjetas de Crédito |
| #162 | Column Resorter | Node 162 | Fase 7 — Tarjetas de Crédito |
| #163 | Rule Engine | Node 163 | Fase 7 — Tarjetas de Crédito |
| #164 | String Manipulation | Node 164 | Fase 7 — Tarjetas de Crédito |
| #165 | Column Filter | Node 165 | Fase 6 — Financiamientos y Débitos |
| #166 | Column Renamer | Node 166 | Fase 6 — Financiamientos y Débitos |
| #167 | Column Filter | Node 167 | Fase 6 — Financiamientos y Débitos |
| #168 | Column Resorter | Node 168 | Fase 6 — Financiamientos y Débitos |
| #169 | Rule Engine | Node 169 | Fase 6 — Financiamientos y Débitos |
| #170 | Joiner | Node 170 | Fase 6 — Financiamientos y Débitos |
| #171 | Joiner | **DAU** | Fase 6 — Financiamientos y Débitos |
| #172 | Rule-based Row Filter | **Financiamientos** | Fase 6 — Financiamientos y Débitos |
| #173 | Joiner | Node 173 | Fase 6 — Financiamientos y Débitos |
| #174 | Joiner | **FINANCIAMIENTOS** | Fase 6 — Financiamientos y Débitos |
| #175 | Column Filter | Node 175 | Fase 6 — Financiamientos y Débitos |
| #176 | Column Filter | Node 176 | Fase 6 — Financiamientos y Débitos |
| #177 | Column Renamer | Node 177 | Fase 6 — Financiamientos y Débitos |
| #178 | Rule Engine | Node 178 | Fase 6 — Financiamientos y Débitos |
| #179 | Column Resorter | Node 179 | Fase 6 — Financiamientos y Débitos |
| #180 | Column Filter | Node 180 | Fase 5 — Préstamos y Certif/Cuentas |
| #181 | Column Filter | Node 181 | Fase 5 — Préstamos y Certif/Cuentas |
| #182 | Rule Engine | Node 182 | Fase 5 — Préstamos y Certif/Cuentas |
| #183 | Column Renamer | Node 183 | Fase 5 — Préstamos y Certif/Cuentas |
| #184 | Column Resorter | Node 184 | Fase 5 — Préstamos y Certif/Cuentas |
| #185 | Rule-based Row Filter | **Pasivos** | Fase 5 — Préstamos y Certif/Cuentas |
| #186 | Joiner | **Pasivos** | Fase 5 — Préstamos y Certif/Cuentas |
| #187 | Number to String | Node 187 | Fase 5 — Préstamos y Certif/Cuentas |
| #188 | Rule Engine | Node 188 | Fase 5 — Préstamos y Certif/Cuentas |
| #189 | Rule-based Row Filter | Node 189 | Fase 5 — Préstamos y Certif/Cuentas |
| #190 | Number to String | Node 190 | Fase 5 — Préstamos y Certif/Cuentas |
| #191 | Joiner | **Préstamos** | Fase 5 — Préstamos y Certif/Cuentas |
| #193 | Rule Engine | Node 193 | Fase 5 — Préstamos y Certif/Cuentas |
| #194 | Column Filter | Node 194 | Fase 5 — Préstamos y Certif/Cuentas |
| #195 | Column Filter | Node 195 | Fase 5 — Préstamos y Certif/Cuentas |
| #196 | Column Renamer | Node 196 | Fase 5 — Préstamos y Certif/Cuentas |
| #197 | Rule Engine | Node 197 | Fase 5 — Préstamos y Certif/Cuentas |
| #198 | Rule-based Row Filter | **Préstamos** | Fase 5 — Préstamos y Certif/Cuentas |
| #199 | Column Resorter | Node 199 | Fase 5 — Préstamos y Certif/Cuentas |
| #200 | Cell Splitter | Node 200 | Fase 5 — Préstamos y Certif/Cuentas |
| #201 | Column Filter | Node 201 | Fase 5 — Préstamos y Certif/Cuentas |
| #202 | Rule-based Row Filter | **Pensiones** | Fase 4 — Seguros y Fondos de Pensión |
| #203 | Rule Engine | Node 203 | Fase 4 — Seguros y Fondos de Pensión |
| #205 | Column Resorter | Node 205 | Fase 4 — Seguros y Fondos de Pensión |
| #208 | Joiner | **Pensiones** | Fase 4 — Seguros y Fondos de Pensión |
| #209 | Column Filter | Node 209 | Fase 4 — Seguros y Fondos de Pensión |
| #210 | Rule Engine | Node 210 | Fase 4 — Seguros y Fondos de Pensión |
| #211 | Column Renamer | Node 211 | Fase 4 — Seguros y Fondos de Pensión |
| #212 | Column Filter | Node 212 | Fase 4 — Seguros y Fondos de Pensión |
| #213 | Column Renamer | Node 213 | Fase 4 — Seguros y Fondos de Pensión |
| #214 | Rule Engine | Node 214 | Fase 4 — Seguros y Fondos de Pensión |
| #215 | Rule-based Row Filter | **Seguros** | Fase 4 — Seguros y Fondos de Pensión |
| #216 | Column Filter | Node 216 | Fase 4 — Seguros y Fondos de Pensión |
| #217 | Rule Engine | Node 217 | Fase 4 — Seguros y Fondos de Pensión |
| #218 | Column Resorter | Node 218 | Fase 4 — Seguros y Fondos de Pensión |
| #219 | Joiner | **Seguros** | Fase 4 — Seguros y Fondos de Pensión |
| #220 | Column Filter | Node 220 | Fase 4 — Seguros y Fondos de Pensión |
| #222 | Concatenate | Node 222 | Fase 8 — cola y salida |
| #224 | Rule Engine | Node 224 | Fase 4 — Seguros y Fondos de Pensión |
| #225 | Rule Engine | Node 225 | Fase 7 — Tarjetas de Crédito |
| #226 | File Reader | **Usuarios** | Fase 8 — cola y salida |
| #227 | Number to String | Node 227 | Fase 8 — cola y salida |
| #229 | Rule Engine | Node 229 | Fase 6 — Financiamientos y Débitos |
| #231 | GroupBy | Node 231 | — |
| #232 | Rule Engine | Node 232 | Fase 4 — Seguros y Fondos de Pensión |
| #235 | GroupBy | Node 235 | Fase 7 — Tarjetas de Crédito |
| #236 | Filtros Temp | Node 236 | Fase 3 — filtros de rama y familia |
| #237 | Rule Engine | Node 237 | Fase 3 — filtros de rama y familia |
| #238 | Rule Engine | Node 238 | Fase 3 — filtros de rama y familia |
| #239 | String Manipulation | Node 239 | Fase 7 — Tarjetas de Crédito |
| #240 | String Manipulation | Node 240 | Fase 7 — Tarjetas de Crédito |
| #241 | String Manipulation | Node 241 | Fase 1 — base y fechas |
| #242 | Rule-based Row Filter | Node 242 | Fase 5 — Préstamos y Certif/Cuentas |
| #243 | Rule Engine | Node 243 | Fase 4 — Seguros y Fondos de Pensión |
| #377 | Rule-based Row Filter | Node 377 | Fase 8 — cola y salida |
| #382 | Column Renamer | Node 382 | Fase 1 — base y fechas |
| #385 | File Reader | **Salesforce gestiones** | Fase 1 — base y fechas |
| #386 | String Manipulation | Node 386 | Fase 1 — base y fechas |
| #387 | Joiner | Node 387 | Fase 1 — base y fechas |
| #389 | Rule Engine | **Etapa de Gestion** | Fase 1 — base y fechas |
| #390 | Rule Engine | Node 390 | Fase 1 — base y fechas |
| #391 | Column Filter | Node 391 | Fase 1 — base y fechas |
| #398 | Rule Engine | Node 398 | Fase 1 — base y fechas |
| #400 | String Manipulation | Node 400 | Fase 4 — Seguros y Fondos de Pensión |
| #401 | Rule Engine | Node 401 | Fase 4 — Seguros y Fondos de Pensión |
| #408 | Rule-based Row Filter | Node 408 | Fase 1 — base y fechas |
| #410 | Rule Engine | Node 410 | Fase 1 — base y fechas |
| #412 | Column Renamer | Node 412 | Fase 1 — base y fechas |
| #416 | Joiner | Node 416 | Fase 8 — cola y salida |
| #417 | Rule-based Row Filter | Node 417 | Fase 8 — cola y salida |
| #418 | Column Filter | Node 418 | Fase 8 — cola y salida |
| #426 | Excel Reader | **Gerente de Agencias** | Fase 2 — maestro y jefe de agencia |
| #427 | Excel Reader | **Peso Puestos** | Fase 2 — maestro y jefe de agencia |
| #428 | Joiner | Node 428 | Fase 2 — maestro y jefe de agencia |
| #429 | Sorter | Node 429 | Fase 2 — maestro y jefe de agencia |
| #430 | GroupBy | Node 430 | Fase 2 — maestro y jefe de agencia |
| #431 | Rule Engine | Node 431 | Fase 2 — maestro y jefe de agencia |
| #432 | Rule-based Row Filter | Node 432 | Fase 2 — maestro y jefe de agencia |
| #452 | Rule-based Row Filter | Node 452 | Fase 8 — cola y salida |
| #455 | Rule-based Row Filter | Node 455 | Fase 8 — cola y salida |
| #458 | Number to String | Node 458 | Fase 2 — maestro y jefe de agencia |
| #459 | String to Number | Node 459 | Fase 2 — maestro y jefe de agencia |
