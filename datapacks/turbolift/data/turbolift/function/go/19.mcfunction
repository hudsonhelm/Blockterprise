function turbolift:open/19
execute at @s run tp @s 81.5 63.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 19
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 62 - Saucer",color:"aqua"}
