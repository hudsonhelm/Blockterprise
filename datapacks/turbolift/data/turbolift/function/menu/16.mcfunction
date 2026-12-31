execute if entity @s[type=minecraft:player] run tellraw @s {text:"Turbolift - Saucer shaft (Deck 13)",color:"gold",bold:true}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"Select a destination:",color:"gray"}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"[ Deck 11 ]",color:"aqua",underlined:true,click_event:{action:"run_command",command:"/trigger tl_select set 14"}}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"[ Deck 12 ]",color:"aqua",underlined:true,click_event:{action:"run_command",command:"/trigger tl_select set 15"}}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"[ Deck 14 ]",color:"aqua",underlined:true,click_event:{action:"run_command",command:"/trigger tl_select set 17"}}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"[ Deck 15 ]",color:"aqua",underlined:true,click_event:{action:"run_command",command:"/trigger tl_select set 18"}}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"[ Bridge ]",color:"aqua",underlined:true,click_event:{action:"run_command",command:"/trigger tl_select set 19"}}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"Transfer: exit here and cross the Deck 13 corridor to the other shaft.",color:"yellow"}
