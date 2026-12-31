execute if entity @s[type=minecraft:player] run tellraw @s {text:"Turbolift - Saucer shaft (Deck 50)",color:"gold",bold:true}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"Select a destination:",color:"gray"}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"[ Deck 42 ]",color:"aqua",underlined:true,click_event:{action:"run_command",command:"/trigger tl_select set 14"}}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"[ Deck 46 ]",color:"aqua",underlined:true,click_event:{action:"run_command",command:"/trigger tl_select set 15"}}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"[ Deck 54 ]",color:"aqua",underlined:true,click_event:{action:"run_command",command:"/trigger tl_select set 17"}}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"[ Deck 58 ]",color:"aqua",underlined:true,click_event:{action:"run_command",command:"/trigger tl_select set 18"}}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"[ Deck 62 ]",color:"aqua",underlined:true,click_event:{action:"run_command",command:"/trigger tl_select set 19"}}
execute if entity @s[type=minecraft:player] run tellraw @s {text:"Transfer: exit here and cross the deck 50 corridor to the other shaft.",color:"yellow"}
