In your reflection file, answer the following. Be honest and specific; there are no wrong answers here, but you must write this yourself, without AI. That also means you shouldn't "have AI outline it and then write it" or "write it and then have AI edit / clean it up." Just give us human thoughts here... please. (Approx. 250-750 words total.)

## Describe your process. At a high level, how did you go about creating this project?

Over the semester I had a running list of things I was interested in making a final project about, from home improvement, to a teaching "side car" app, to an in-class team simulation. This project came out of a written case I made about Tesla vs Wayma tech stacks that I teach in three of my classes.I wanted students to have an interactive experience learning how to manage a business with relatively complex AI metrics and tradeoffs. I build this over the course of about a week and a half using Claude Code (in VS Code) and Codex.


## What AI tools and strategies did you use? What models did you choose, and were you using them in a browser chat, in something like Cursor, in the command line, etc? Did you use an agentic process like in HW10, or something else?

I used Claude Code in VS Code and Codex in terminal. I chose Opus 5.5 High and GPT 6.2 Sol High, they both work very well and do not cost as much as Fable/Astra for what I needed. I often would have agents working on one task (voices) while I asked another swarm of agents to work on visualizations for the instructor.

## Why did you make the choices above?

Over the semester I tried many differnet formats, I've coded with Copilot, Kivo, and others. Overall I have found Opus 5.5 to have the fewest bugs, align better with what I wanted, and overall run longer than Codex does or any other platform. I would use Fable if I had unlimited credits, but I have a paid account that burns through quickly.

## Where did AI get it wrong? Describe at least one time a tool was confidently incorrect, proposed something that couldn't work, or introduced a bug it then couldn't find, and what you did about it. Or, at the very least, tell us about something it did that you disagreed with and changed. These observations are what we use to build the class's shared best practices, so be specific.

Claude's writing kept falling into the same patterns: fragments like "This is one fog night," lists of three, and padded scene-setting ("a foggy Pittsburgh bridge in the fog"). I rejected it four times before plain human speech became the default. My takeaway: name the specific pattern you dislike, since "make it better" doesn't work, and check every new piece of text for it, because it creeps back in.

In the first design of the game the AI had a bunch of decisions that students would make right away about "target recall rate" and "target precision rate", before introducing the company or telling them what those rates meant. I added an orientation setting and made sure any rates or decisions students have to make they have reasonable information to support the decision instead of just guessing.


## What changed from your pre-113 approach? Compare your approach to how you might have approached the project before 15-113. What has changed, if anything? Do you feel more or less well-equipped to create projects like this within a reasonable time frame?

Part of it was settling on a tech stack that I was confident in, and another was how to steer AI. I now have skills, understandings of the kinds of mistakes AI makes, knowledge of how to have AI write tests and check its work. I also learned about spec driven development, and spend more time planning before I start building. I feel well equipped having done so many projects in this course.

## What might you do with this project with more time?

I will keep working on this project. First I will do several play test runs and get it as good as I can, then have my teaching assistants run through it and get feedback. It would be cool to have one part of the game be to analyze a dataset using an AI assistant so students could get a chance to prompt AI to find some average time they need or something. 