scoreboard players add @s vc_cd 0
execute if score @s vc_cd matches 1.. run function visitor_center:deny_cooldown
execute if score @s vc_cd matches 0 run function visitor_center:teleport
