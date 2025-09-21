import logging
import random
import os
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from datetime import datetime, timedelta

TELEGRAM_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN_HERE" 
active_users = set()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logger = logging.getLogger(__name__)


PROCRASTINATION_BLAMES = [
    "Heard you're making a to-do list for your to-do lists. Very meta. Still not doing anything, though.",
    "Breaking news: That task you've been avoiding has now been declared a historical monument. Congrats on your contribution to ancient history.",
    "Are you avoiding your tasks or are you just giving them time to 'marinate'? Let's be real, they're starting to smell.",
    "Your ability to do anything but the one thing you're supposed to do is truly an art form. You should open a gallery. Tomorrow, of course.",
    "I see you're still waiting for the perfect moment. Spoiler alert: it was yesterday, while you were watching cat videos.",
    "Did you know 'procrastination' comes from the Latin for 'in favor of tomorrow'? You're not lazy, you're just... classical.",
    "That deadline is getting closer. Don't worry, I'm sure it's just as scared of you as you are of it.",
    "I've calculated the heat death of the universe. It will happen before you finish that email. Get to it.",
    "Remember that 'quick 5-minute task'? It's been 3 days. It now qualifies for a pension.",
    "You haven't started yet because you're 'researching'? At this point, you could write a Ph.D. thesis on the history of not starting things."
]

PERFECTIONISM_BLAMES = [
    "Still tweaking the font color on slide 3? The Roman Empire was built and fell in less time. And they didn't even have PowerPoint.",
    "You've reviewed that one-sentence email 47 times. Are you sending it to a world leader or just Dave from accounting? Hit send before it becomes sentient.",
    "Remember: 'Done' is better than 'perfect'. Right now, you have neither. How's that for motivation?",
    "Your project plan is so detailed it includes a contingency for a meteor strike. Maybe just... start?",
    "You're not a perfectionist, you're a 'finish-o-phobe'. It's okay, the first step is admitting you have a problem. The second step is actually doing the work.",
    "That's a lovely shade of blue. It was also a lovely shade of blue twelve revisions ago. The project won't win a design award if it never exists.",
    "You've spent more time organizing your tasks than the total time it would take to complete them. The system is flawless. The execution is... pending.",
    "I get it, you have high standards. So high, in fact, they live in the clouds, far away from the land of 'Actually Getting Things Done'.",
    "You're polishing a pebble like it's a diamond. It's still a rock. A very shiny, very unfinished rock.",
    "Is it perfect yet? No? Shocker. Let me know when you've color-coded your code comments by emotional intent."
]


async def send_blame_message(context: ContextTypes.DEFAULT_TYPE):
    """Selects and sends a random blame message."""
    chat_id = context.job.chat_id
    
    if random.random() > 0.5:
        blame_list = PROCRASTINATION_BLAMES
    else:
        blame_list = PERFECTIONISM_BLAMES
        
    message = random.choice(blame_list)
    
    try:
        await context.bot.send_message(chat_id=chat_id, text=message)
        logger.info(f"Sent blame to {chat_id}: {message}")
    except Exception as e:
        logger.error(f"Failed to send message to {chat_id}: {e}")
        active_users.discard(chat_id)
        
        jobs = context.application.job_queue.get_jobs_by_name(str(chat_id))
        for job in jobs:
            job.schedule_removal()
        logger.info(f"Removed inactive user and jobs for {chat_id}")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the /start command."""
    chat_id = update.effective_chat.id
    user_name = update.effective_user.first_name

    welcome_message = (
        f"Ah, another one seeks the sweet sting of accountability, {user_name}.\n\n"
        "I'm the Blamer Bot. I'll be popping in randomly to remind you that your dreams and your to-do list are growing further apart.\n\n"
        "Don't worry, it's all in good fun. Mostly.\n\n"
        "Use `/blame_me_now` if you need an instant reality check, or `/stop` if you can't handle the truth. Good luck, you'll need it."
    )
    
    await update.message.reply_text(welcome_message)

    if chat_id not in active_users:
        active_users.add(chat_id)
        
        
        context.application.job_queue.run_repeating(
            send_blame_message,
            interval=timedelta(hours=random.uniform(2, 5)),
            first=timedelta(seconds=random.randint(10, 30)), 
            chat_id=chat_id,
            name=str(chat_id) 
        )
        logger.info(f"User {chat_id} started the bot. Scheduled random blames.")
    else:
        logger.info(f"User {chat_id} re-started the bot. Jobs are already running.")


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the /stop command."""
    chat_id = update.effective_chat.id
    
    if chat_id in active_users:
        active_users.discard(chat_id)
        
        
        jobs = context.application.job_queue.get_jobs_by_name(str(chat_id))
        if not jobs:
            await update.message.reply_text("You have no active blame schedules. But I'm watching.")
            return

        for job in jobs:
            job.schedule_removal()
            
        logger.info(f"User {chat_id} stopped the bot. All jobs removed.")
        
        stop_message = (
            "Fine, run away. Your tasks will still be here when you get back, "
            "probably buried under a mountain of guilt. Farewell... for now."
        )
        await update.message.reply_text(stop_message)
    else:
        await update.message.reply_text("You weren't even on my list. Feeling left out?")


async def blame_me_now(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a blame message on demand."""
    chat_id = update.effective_chat.id
    logger.info(f"User {chat_id} requested an instant blame.")
    
    
    
    temp_job = type('Job', (object,), {'chat_id': chat_id})()
    temp_context = type('Context', (object,), {'bot': context.bot, 'job': temp_job})()
    
    await send_blame_message(temp_context)


def main() -> None:
    """Start the bot."""
    if TELEGRAM_TOKEN == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        print("!!! ERROR: Please replace 'YOUR_TELEGRAM_BOT_TOKEN_HERE' with your actual Telegram bot token. !!!")
        return

    
    application = Application.builder().token(TELEGRAM_TOKEN).build()

    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stop", stop))
    application.add_handler(CommandHandler("blame_me_now", blame_me_now))

    
    print("Bot is running...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
