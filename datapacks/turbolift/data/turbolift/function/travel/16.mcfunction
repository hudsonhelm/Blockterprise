scoreboard players add @s tl_cd 0
execute if score @s tl_cd matches 1.. run function turbolift:deny_cooldown
execute if score @s tl_cd matches 0 run function turbolift:go/16
