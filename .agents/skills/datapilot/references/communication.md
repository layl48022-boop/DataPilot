# Charts and reports

Use a time line for a comparable time series, sorted bars for category comparisons, and an interval plot for uncertainty. Show distributions or small multiples when an aggregate hides meaningful variation. Start a count or total bar at zero. Avoid dual axes when aligned plots can tell the story. Plot missing dates as gaps unless a real zero is known. Keep an immature retention cell blank. Label the unit, date grain and sample scope. Use a quiet palette, one accent for the main comparison and only useful data labels.

For files, a small Matplotlib figure saved to PNG is usually enough. Give labels space to fit, use readable text and preview the actual file. If the default font cannot display the report language, use an available font that supports it. Put the main finding next to the figure and include a readable caption so the figure is intelligible by itself.

Only write a report on request. Use Markdown by default and choose a structure that reflects the question. Lead with what the results mean, then show the few comparisons and limitations needed to support the answer. Keep proposed actions tied to an observed issue and state what would verify them. Separate measured effects from assumptions or forecasts.

For HTML, make a simple document with a readable single column, local chart links and a UTF-8 declaration. Escape labels and other source text, keep assets relative and avoid external dependencies. Before sharing, check figures against actual calculations, remove private paths and unnecessary individual identifiers, and verify that the document still reads sensibly on a narrow screen.
