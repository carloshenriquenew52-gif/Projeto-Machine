\# Dicionário de dados — mmorpg\_tibia\_rba\_multiaccount.csv



| Coluna | Tipo | Uso | Justificativa |

|---|---|---|---|

| event\_id | discreta (identificador) | removida | identificador, não feature |

| login\_timestamp | temporal | derivada em hora/dia\_semana/minuto\_do\_dia | base para features temporais |

| account\_id | nominal (alta cardinalidade) | mantida | chave de agregação por conta (avaliação e fila por conta) |

| ip\_address | nominal (alta cardinalidade) | removida | usada no contexto |

| country | nominal (baixa cardinalidade) | One-Hot | poucos valores |

| region | nominal (baixa cardinalidade) | One-Hot | poucos valores |

| city | nominal (média cardinalidade) | removida | redundante com region |

| asn | nominal | removida | alta cardinalidade |

| browser\_name | nominal | removida | redundante com device\_fp |

| browser\_version | nominal | removida | redundante com browser\_major\_ord |

| browser\_major\_ord | ordinal | mantida | ordem das versões importa |

| device\_type | nominal (baixa cardinalidade) | One-Hot | poucos valores |

| os\_name | nominal | removida | redundante com device\_fp |

| os\_major\_ord | ordinal | mantida | ordem das versões importa |

| user\_agent | nominal (alta cardinalidade) | removida | redundante |

| rtt\_ms | contínua | mantida | única variável contínua |

| login\_successful | binária (rótulo auxiliar) | mantida como rótulo | alvo alternativo |

| is\_shared\_ip\_legit | binária (rótulo auxiliar) | mantida como rótulo | rótulo auxiliar |

| is\_multi\_account | binária (alvo principal) | mantida como rótulo | alvo do supervisionado |



\## Features derivadas



| Feature | Tipo | Origem |

|---|---|---|

| hora | discreta | login\_timestamp.dt.hour |

| dia\_semana | discreta | login\_timestamp.dt.dayofweek |

| minuto\_do\_dia | discreta | hora\*60 + minuto |

| device\_fp | nominal (chave) | device\_type + os\_name + browser\_name + browser\_version |

| contexto | nominal (chave) | device\_fp + ip\_address |

| n\_contas\_no\_contexto | discreta | groupby(contexto).nunique(account\_id) |

| n\_contextos\_por\_conta | discreta | groupby(account\_id).nunique(contexto) |

