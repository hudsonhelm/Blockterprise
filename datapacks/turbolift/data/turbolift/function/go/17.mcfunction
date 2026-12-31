function turbolift:open/17
execute at @s run tp @s 81.5 55.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 17
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 54 - Saucer",color:"aqua"}
