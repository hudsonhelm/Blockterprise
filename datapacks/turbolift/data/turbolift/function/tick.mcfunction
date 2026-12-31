execute if score $boot tl_boot matches 1.. run scoreboard players remove $boot tl_boot 1
execute if score $boot tl_boot matches 0 run function turbolift:boot
scoreboard players add @a tl_cd 0
scoreboard players add @a tl_select 0
scoreboard players add @a tl_stop 0
scoreboard players add @a tl_leave 0
scoreboard players add @a tl_seen 0
execute as @a[tag=!tl_ready] run function turbolift:join
execute as @a[tag=tl_ready] unless score @s tl_leave = @s tl_seen run function turbolift:relog
execute as @a[scores={tl_cd=1..}] run scoreboard players remove @s tl_cd 1
execute as @a[scores={tl_select=1..}] run function turbolift:select
execute as @a run scoreboard players enable @s tl_select
function turbolift:tick_buttons
function turbolift:tick_doors
