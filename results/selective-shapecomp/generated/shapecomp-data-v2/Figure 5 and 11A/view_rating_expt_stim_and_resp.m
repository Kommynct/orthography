% plot shape pairs and average similarity between pairs averaged across 14 observers
% Data is used to build Figure 5B from Morgenstern et al (2021). An image computable model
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


%% view stimuli
h = figure('units','normalized','outerposition',[0 0 1 1]); set(h,'Color','w');
for n = 1:length(rate_stim)
    shape1 = rate_stim(n).shape1;
    shape2 = rate_stim(n).shape2;
    rating = mratings(n);
    clf
    subplot(1,2,1);
  
    patch(shape1(:,1), shape1(:,2),'k');axis off; axis image;
    title(['mean rating (n=14):' num2str(rating)]); 
     subplot(1,2,2);
 
    patch(shape2(:,1), shape2(:,2),'k'); axis off; axis image;
    title('Press any key to next shape pair...');
    pause;
end
 