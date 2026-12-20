"""Seven low-credit AI world features for SENKA."""
import time
import html
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardButton, InlineKeyboardMarkup
from database import col
from service_player import user_lang
from ui import Out, action, nav
from security import make_cb
import service_ai_world as aiw

router=Router()

def _t(lang,fa,en): return fa if lang=="fa" else en

def _safe(doc,key,default=""):
    return html.escape(str(doc.get(key,default) or default), quote=False)

@action("aiw")
async def ai_world_menu(ctx,arg):
    L=ctx.lang
    text=_t(L,"<b>SENKA AI World Engine</b>\nهفت سامانه‌ی هوشمند جهان در دسترس‌اند. محتوا تا زمان انقضا ذخیره می‌شود و برای بازدید دوباره اعتبار مصرف نمی‌کند.",
              "<b>SENKA AI World Engine</b>\nSeven intelligent world systems. Generated content is cached until expiry, so revisiting does not spend credits.")
    rows=[
      [(_t(L,"مأموریت هوشمند","AI Mission"),"aim",""),(_t(L,"رویداد جهان","World Event"),"aie","")],
      [(_t(L,"پرونده شخصیت","Character Dossier"),"aid",""),(_t(L,"قرارداد جایزه","Bounty Contract"),"aib","")],
      [(_t(L,"مربی هوشمند","AI Coach"),"aic",""),(_t(L,"تاریخ‌نگار جهان","World Chronicle"),"aih","")],
      [(_t(L,"معمای روز","Daily Riddle"),"aiz","")],nav(ctx)]
    return Out(text,rows)

@action("aim")
async def ai_mission(ctx,arg):
    d=await aiw.mission(ctx.uid,ctx.lang); L=ctx.lang
    state=await aiw.progress(ctx.uid,"mission")
    goal=max(1,int(d.get("goal",1))); current=min(goal,int(state.get("progress",0)))
    status=_t(L,"تکمیل شد","Completed") if state.get("completed") else f"{current}/{goal}"
    text=f"<b>{_safe(d,'title_fa' if L=='fa' else 'title_en','Mission')}</b>\n{_safe(d,'story_fa' if L=='fa' else 'story_en')}\n\n{_safe(d,'tip_fa' if L=='fa' else 'tip_en')}\n{_t(L,'پیشرفت','Progress')}: <b>{status}</b>"
    return Out(text,[nav(ctx,("aiw",""))])

@action("aie")
async def ai_event(ctx,arg):
    d=await aiw.world_event(); L=ctx.lang
    return Out(f"<b>{_safe(d,'title_fa' if L=='fa' else 'title_en')}</b>\n{_safe(d,'opening_fa' if L=='fa' else 'opening_en')}\n\n{_safe(d,'chapter_fa' if L=='fa' else 'chapter_en')}",[nav(ctx,("aiw",""))])

@action("aid")
async def ai_dossier(ctx,arg):
    d=await aiw.dossier(ctx.uid,ctx.lang); L=ctx.lang
    if not d: return Out(ctx.t("not_registered"),[nav(ctx)])
    return Out(f"<b>{_safe(d,'headline_fa' if L=='fa' else 'headline_en')}</b>\n{_safe(d,'summary_fa' if L=='fa' else 'summary_en')}\n\n{_safe(d,'record_fa' if L=='fa' else 'record_en')}",[nav(ctx,("aiw",""))])

@action("aib")
async def ai_bounty(ctx,arg):
    d=await aiw.bounty(ctx.uid,ctx.lang); L=ctx.lang
    state=await aiw.progress(ctx.uid,"bounty")
    goal=max(1,int(d.get("goal",1))); current=min(goal,int(state.get("progress",0)))
    status=_t(L,"تکمیل شد","Completed") if state.get("completed") else f"{current}/{goal}"
    return Out(f"<b>{_safe(d,'title_fa' if L=='fa' else 'title_en')}</b>\n{_safe(d,'brief_fa' if L=='fa' else 'brief_en')}\n\n{_t(L,'پیشرفت','Progress')}: <b>{status}</b>\n{_t(L,'این قرارداد فعلاً روایی است و پاداش اقتصادی مستقل ندارد.','This contract is currently narrative-only and has no separate economy reward.')}",[nav(ctx,("aiw",""))])

@action("aic")
async def ai_coach_prompt(ctx,arg):
    await col("inputs").update_one({"user_id":ctx.uid},{"$set":{"kind":"ai_coach","at":time.time()}},upsert=True)
    return Out(_t(ctx.lang,"سؤالت درباره مسیر پیشرفت شخصیتت رو بفرست. پاسخ‌های تکراری تا یک روز ذخیره می‌شن.","Send a question about your character progression. Repeated questions are cached for one day."),[nav(ctx,("aiw",""))])

@action("aih")
async def ai_chronicle(ctx,arg):
    d=await aiw.chronicle(); L=ctx.lang
    return Out(f"<b>{_safe(d,'title_fa' if L=='fa' else 'title_en')}</b>\n{_safe(d,'body_fa' if L=='fa' else 'body_en')}",[nav(ctx,("aiw",""))])

@action("aiz")
async def ai_riddle(ctx,arg):
    d=await aiw.puzzle(); L=ctx.lang
    attempt_id=f"{time.strftime('%Y-%m-%d',time.gmtime())}:{ctx.uid}"
    prior=await col("ai_world_riddle_attempts").find_one({"_id":attempt_id})
    if prior:
        return Out(_t(L,"امروز قبلاً در این معما شرکت کرده‌ای.","You have already attempted today's riddle."),[nav(ctx,("aiw",""))])
    await col("inputs").update_one({"user_id":ctx.uid},{"$set":{"kind":"ai_riddle","at":time.time()}},upsert=True)
    text=f"<b>{_t(L,'معمای روز','Daily Riddle')}</b>\n{_safe(d,'question_fa' if L=='fa' else 'question_en')}\n\n{_t(L,'پاسخت را در پیام بعدی بفرست.','Send your answer in the next message.')}"
    return Out(text,[nav(ctx,("aiw",""))])

@router.message(Command("aiworld"))
async def aiworld_command(message:Message):
    if not message.from_user: return
    lang=await user_lang(message.from_user.id) or "fa"
    label=_t(lang,"باز کردن جهان هوشمند","Open AI World")
    kb=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=label,callback_data=make_cb("aiw","",message.from_user.id))]])
    await message.answer(_t(lang,"هفت سامانه‌ی هوشمند SENKA","Seven SENKA AI world systems"),reply_markup=kb)

class PendingAIWorldFilter:
    """Only a player who opened the AI Coach / Daily Riddle prompt (last 5 minutes) is taken by this router.
    This router runs BEFORE the main one: a handler without a filter that just returns marks the update as handled,
    so every typed message (the character name during registration, the word commands) was swallowed with no reply."""
    async def __call__(self, message: Message) -> bool:
        if not message.from_user or message.chat.type != "private" or not message.text or message.text.startswith("/"):
            return False
        pending = await col("inputs").find_one(
            {"user_id": message.from_user.id, "kind": {"$in": ["ai_coach", "ai_riddle"]}, "at": {"$gte": time.time() - 300}},
            {"_id": 1})
        return bool(pending)

@router.message(PendingAIWorldFilter())
async def ai_coach_message(message:Message):
    if not message.from_user: return
    pending=await col("inputs").find_one({"user_id":message.from_user.id,"kind":"ai_coach"})
    if not pending: 
        pending=await col("inputs").find_one({"user_id":message.from_user.id,"kind":"ai_riddle"})
        if not pending: return
        await col("inputs").delete_one({"user_id":message.from_user.id,"kind":"ai_riddle"})
        lang=await user_lang(message.from_user.id) or "fa"
        d=await aiw.puzzle(lang)
        expected=str(d.get("answer_fa" if lang=="fa" else "answer_en","")).strip().casefold()
        supplied=message.text.strip().casefold()
        ok=bool(expected and supplied==expected)
        await col("ai_world_riddle_attempts").update_one({"_id":f"{time.strftime('%Y-%m-%d',time.gmtime())}:{message.from_user.id}"},{"$set":{"correct":ok,"answer":message.text[:200],"at":time.time()}},upsert=True)
        explanation=_safe(d,"explain_fa" if lang=="fa" else "explain_en")
        await message.answer(_t(lang,"درست بود." if ok else "این پاسخ درست نبود.", "Correct." if ok else "That answer was not correct.")+"\n"+explanation)
        return
    await col("inputs").delete_one({"user_id":message.from_user.id,"kind":"ai_coach"})
    lang=await user_lang(message.from_user.id) or "fa"
    answer,spent=await aiw.coach(message.from_user.id,message.text[:1000],lang)
    await message.answer(html.escape(str(answer or ""), quote=False))
