


#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#
# Load Libraries
#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#


library(here)
library(dplyr)
library(tidyverse)
library(ggplot2)
library(ggrepel)
library(xtable)

library(gmodels)
library(DescTools)
library(qqplotr)
library(dunn.test)
library(rstatix)

library(afex); 
library(parallel); 
library(car); 
library(emmeans)
library(lme4)
library(Matrix)
library(coin)
library(readxl)

library(jtools)
library(report)

library(BSDA)

library(knitr)

#install.packages("ggpubr")
#or
#if(!require(devtools)) install.packages("devtools")
#devtools::install_github("kassambara/ggpubr")

library(ggpubr)

library(ggbeeswarm)
library(reshape2)
library(pander)
library(tinytex)      # Lightweight LaTeX distribution to compile PDFs

library(cowplot)

library(kableExtra)
library(xtable)


library(janitor)

library(RColorBrewer)
#display.brewer.all()

library(purrr)

library(ggh4x)

library(broom)

library(FSA)

#here()

# Set options to display all decimal places
options(digits = 10)


#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#
# Function : Helper function to escape LaTeX special characters in captions
#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#

escape_latex_caption <- function(caption) {
  caption <- gsub("&", "\\\\&", caption)
  caption <- gsub("%", "\\\\%", caption)
  #caption <- gsub("\\$", "\\\\\\$", caption)
  caption <- gsub("#", "\\\\#", caption)
  #caption <- gsub("_", "\\\\_", caption)  # If you want to escape underscores too
  #caption <- gsub("{", "\\\\{", caption)  # If you want to escape curly braces too
  #caption <- gsub("}", "\\\\}", caption)  # If you want to escape curly braces too
  #caption <- gsub("~", "\\\\textasciitilde", caption)  # Escape tilde
  #caption <- gsub("^", "\\\\^", caption)  # Escape caret
  #caption <- gsub("`", "\\\\textbacktick", caption)  # Escape backticks
  
  return(caption)
}


#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#
# Function : Print table function for pdf generation
#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#

print_table <- function(data, caption = "") {
  
  # Escape special LaTeX characters in the caption
  caption <- escape_latex_caption(caption)
  
  # Check if we're knitting (either to HTML or PDF), or if we're in the RStudio editor
  if (!is.null(knitr::opts_knit$get("rmarkdown.pandoc.to"))) {
    # Check the output format
    output_format <- knitr::opts_knit$get("rmarkdown.pandoc.to")
    
    # Create the table for LaTeX, HTML, or Word output
    if (output_format == "latex") {
      # For PDF (LaTeX), use LaTeX table formatting
      table <- kable(data, caption = caption, format = "latex", booktabs = TRUE)
      
      # Customize table for LaTeX outputs
      table <- table %>%
        kable_styling(
          font_size = 10,
          position = "center",
          full_width = FALSE,
          latex_options = c("scale_down", "HOLD_position", "repeat_header")
        ) %>%
        row_spec(0, bold = TRUE)
    } else if (output_format == "html") {
      # For HTML output, use HTML tables
      table <- kable(data, caption = caption, format = "html", table.attr = "class='table table-bordered'")
      
      # Customize table for HTML outputs
      table <- table %>%
        kable_styling(bootstrap_options = c("striped", "hover", "condensed"))
    } else if (output_format == "docx") {
      # For Word output, use default kable format
      table <- kable(data, caption = caption, format = "pandoc")
    } else {
      # For other outputs, just use pandoc format (works for RMarkdown default)
      table <- kable(data, caption = caption)
    }
    
    return(table)
  } else {
    # If not knitting, return the table using pander for viewing in the editor/console
    pander::pander(data, caption = caption)
  }
}



#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#
# Function : Run Spearman Correlation
#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#
run_spearman <- function(df, var1, var2) {
  # Extract vectors dynamically by column name (string)
  x <- df[[var1]]
  y <- df[[var2]]
  
  #cat("BEFORE check complete cases",length(x))
  
  # Filter to complete cases (non-NA pairs)
  complete <- complete.cases(x, y)
  x <- x[complete]
  y <- y[complete]
  
  #cat("\nAFTER check complete cases",length(x), "\n\n")
  
  result <- cor.test(x, y, method = "spearman")
  
  n <- length(x)  # Number of valid pairs
  
  data.frame(
    correlation = round(result$estimate, 2),
    p_value = result$p.value,
    n = n,
    df = n - 2,
    sig = case_when(
      result$p.value < 0.001 ~ "***",
      result$p.value < 0.01 ~ "**",
      result$p.value < 0.05 ~ "*",
      TRUE ~ "ns")
  )
}



#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#
# Function : Shapiro-Wilk tests with interpretation messages
#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#
check_normality <- function(df, var_name, block, c1, c2) {
  variable <- df[[var_name]]
  result <- shapiro.test(variable)
  
  normality_text <- if (result$p.value > 0.05) {
    #cat(var_name, "is likely normally distributed in", block, c1, c2, "(p =", round(result$p.value, 4), ")\n")
    "Likely normal"
  } else {
    #cat(var_name, "is NOT normally distributed in", block, c1, c2, "(p =", round(result$p.value, 4), ")\n")
    "Not normal"
  }
  
  tibble(
    variable = var_name,
    block = block,
    #recommendation = c1,
    #direction = c2,
    p_value = round(result$p.value,4),
    normality = normality_text
  )
}





#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#
# Function : Plot Correlations for TimeSteps
#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#
plot_correlation <- function(data,
                             x_var,
                             y_var,
                             x_label,
                             y_label,
                             tile_label,
                             group_vars = NULL,
                             facet_var = NULL,
                             split = FALSE,
                             save_path = NULL) {
  
  
  # data  <-  timeStep
  # x_var = "MaxRate"
  # y_var = "Decay"
  # x_label = "MaxRate"
  # y_label = "Decay Values"
  # tile_label  <-  "Scatter Plot with Correlation IBL-Guided split per Direction of Change"
  # group_vars  <-  c("AdaptationP2")
  # facet_var  <-  c("DirectionP2", "decayType")
  # split  <-  TRUE
  
  
  # Rename selected variables for consistency
  data <- data %>% rename(X = all_of(x_var), Y = all_of(y_var))
  
  # Ensure valid group_vars and facet_var
  group_vars <- group_vars[group_vars %in% names(data)]
  # facet_var <- if(!is.null(facet_var) && facet_var %in% names(data)) {
  #   facet_var
  # }
  facet_var <- if (!is.null(facet_var) && all(facet_var %in% names(data))) {
    facet_var
  } else {
    NULL
  }
  
  
  if (split) {
    # Compute correlation separately for each group (and facet if provided)
    cor_data <- data %>%
      group_by(across(all_of(c(group_vars, facet_var)))) %>%
      summarise(
        cor_method = choose_cor_method(X, Y),
        correlation = cor(X, Y, method = first(cor_method)),
        p_value = cor.test(X, Y, method = first(cor_method))$p.value,
        .groups = "drop"
      ) %>%
      mutate(
        p_label = ifelse(p_value < 0.001, "< 0.001", paste0("= ", round(p_value, 3))),
        label = paste0(cor_method, " r = ", round(correlation, 2), " (p ", p_label, ")"),
        y_pos = max(data$Y, na.rm = TRUE) + 0.2 * (1:n()) + 0.2  # Adjust text position
      )
    
    # Define smoothing layer
    smooth_layer <- geom_smooth(method = "lm", se = TRUE)
    
    # Define text layer for correlation labels
    text <- geom_text(
      data = cor_data,
      aes(x = max(data$X, na.rm = TRUE), y = y_pos, label = label, 
          #color = !!sym(group_vars[1])),
          color = !!rlang::sym(as.character(group_vars[1]))),
      show.legend = FALSE,
      hjust = 1.1,
      size = 5,
      inherit.aes = FALSE
    )
    
  } else {
    # Compute single correlation for the entire dataset
    cor_data <- data %>%
      group_by(across(all_of(facet_var))) %>%
      summarise(
        cor_method = choose_cor_method(X, Y),
        correlation = cor(X, Y, method = first(cor_method)),
        p_value = cor.test(X, Y, method = first(cor_method))$p.value
      ) %>%
      mutate(
        p_label = ifelse(p_value < 0.001, "< 0.001", paste0("= ", round(p_value, 3))),
        label = paste0(cor_method, " r = ", round(correlation, 2), " (p ", p_label, ")"),
        y_pos = max(data$Y, na.rm = TRUE) + 0.2  # Adjust text position
      )
    
    # Define smoothing layer
    smooth_layer <- geom_smooth(method = "lm",se = TRUE, aes(group = 1), color = "red")
    
    # Define text layer for correlation labels
    text <- geom_text(
      data = cor_data,
      aes(x = max(data$X, na.rm = TRUE),y = y_pos, label = label),
      hjust = 1.1,
      size = 5,
      inherit.aes = FALSE
    )
    
  }
  
  saveData <- cor_data %>% 
    select(-p_label, -label, -y_pos)
  
  #print_table(saveData)
  
  if (split) {
    p <- ggplot(data, aes(x = X,y = Y, color = !!sym(group_vars[1]),shape = !!sym(group_vars[1]))) +
      geom_point(alpha = 0.75, aes(size = !!sym(group_vars[1]))) +
      labs(title = tile_label, x = x_label, y = y_label,
           color = group_vars[1],
           shape = group_vars[1]) +
      guides(
        #colour = guide_legend(override.aes = list(size = 3)),
        shape = guide_legend(override.aes = list(size = 4)),
        size = "none"
      )
  }else {
    p <- ggplot(data, aes(x = X,y = Y)) +
      geom_point(alpha = 0.75) + 
      labs(title = tile_label, x = x_label, y = y_label)
  }
  
  # Create scatter plot
  p <- p + 
    smooth_layer +
    scale_size_manual(values = c(2,2)) +
    theme_classic() +
    theme(
      panel.border = element_rect(colour = "black", fill = NA, linewidth = 1),
      plot.title = element_text(hjust = 0.5, size = 13, face = "bold"),
      plot.subtitle = element_text(hjust = 0.5, size = 12),
      strip.text = element_text(size = 13, face = "bold"),
      axis.title = element_text(size = 13, face = "bold"),
      axis.text = element_text(size = 13),
      legend.title = element_text(size = 13, face = "bold"),
      legend.text = element_text(size = 13),
      legend.position = "bottom"  ,
      legend.key.width = unit(1.5, "lines")
    )  +
    text
  
  # Add facets if specified
  if (!is.null(facet_var)) {
    #p <- p + facet_nested(vars(!!sym(facet_var)))
    if (length(facet_var) == 1) {
      p <- p + facet_nested(vars(!!sym(facet_var)))
    } else if (length(facet_var) == 2) {
      p <- p + facet_nested(
        rows = vars(!!sym(facet_var[1])),
        cols = vars(!!sym(facet_var[2]))
      )
    }
  }
  
  # Save the plot if a save path is provided
  # if (!is.null(save_path)) {
  #   if (!is.null(group_vars) & !is.null(facet_var)) {
  #     ggsave(save_path,plot = p,width = 8,height = 5,dpi = 300,create.dir = TRUE)
  #   }
  #   else{
  #     ggsave(save_path,plot = p,width = 5,height = 4,dpi = 300,create.dir = TRUE)
  #   }
  # }
  
  print(p)
  
  return(saveData)
}



#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#
# Function : Determine correlation method based on Shapiro-Wilk test
#%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%#
choose_cor_method <- function(x, y) {
  p_x <- shapiro.test(x)$p.value
  p_y <- shapiro.test(y)$p.value
  
  if (p_x > 0.05 & p_y > 0.05) {
    return("pearson")  # Use Pearson if both are normally distributed
  } else {
    return("spearman") # Use Spearman otherwise
  }
}





