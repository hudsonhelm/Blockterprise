function turbolift:open/14
execute at @s run tp @s 81.5 43.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 14
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 11 - Saucer",color:"aqua"}
