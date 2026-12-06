% plot Figure 5B from Morgenstern et al (2021). An image computable model
% of visual shape similarity.

close all; clear all; clc;

% load stimuli
stimname = ['rating_expt',filesep,'stim',filesep,'Fig5B_shapeStim4RatingExpt.mat'];
load(stimname,'rate_stim');

% load data
load(['rating_expt',filesep,'results',filesep,'ShapeSimRatings'],'sim_ratings');
% sim_Ratings is 250x14, where the rows are the raw ratings for 250 shape pairs
% and the columns are data across 14 different observers 

% scale ratings for each observer to range from 0 to 1
sim_ratings= sim_ratings - min(sim_ratings(:));
sim_ratings = 100*sim_ratings./max(sim_ratings(:));
mratings = mean(sim_ratings,2);

% get original ShapeComp distance across shape pairs from expt_stim
for n = 1:length(sim_ratings)
    scdist(n) =rate_stim(n).dist;
end


% plot data
h = figure('units','normalized','outerposition',[0 0 1 1]); set(h,'Color','w');%colordef white;
h = scatter(scdist',mratings,'MarkerFaceColor',[1 0.75 0],'MarkerEdgeColor','none'); 
h.MarkerFaceAlpha = .8;
h.MarkerEdgeAlpha = .8;
h.SizeData = 400;
set(gca,'fontsize',30);
box off;
axis([0.45 3.25 0 100]);
axis square;

